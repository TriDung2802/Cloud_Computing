"""
Bo chay thu (simulator) toi gian cho Amazon States Language, chi ho tro dung nhung
tinh nang ma step-functions/approval-workflow.json dang dung:
  - Choice: And, IsPresent, IsString, StringEquals, NumericEquals, Default
  - Task arn:aws:states:::lambda:invoke voi Parameters (Payload.$ = "$"), ResultSelector,
    ResultPath, Catch States.ALL
  - Task arn:aws:states:::sns:publish (goi ham gia "sns:publish" do test truyen vao)
  - Intrinsic States.Format('...{}...', $.path, ...)
  - Succeed, Fail
JSONPath chi ho tro dang "$" va "$.a.b".

Muc dich: kiem thu logic re nhanh ngay tren may, khong can AWS.
De chay State Machine that tren may, dung AWS Step Functions Local (Docker) hoac deploy len AWS.
"""
import copy

_MISSING = object()


def get_path(data, path):
    if path == "$":
        return data
    if not path.startswith("$."):
        raise ValueError(f"Unsupported path {path}")
    current = data
    for key in path[2:].split("."):
        if not isinstance(current, dict) or key not in current:
            return _MISSING
        current = current[key]
    return current


def set_path(data, path, value):
    if path == "$":
        return value
    result = copy.deepcopy(data)
    keys = path[2:].split(".")
    target = result
    for key in keys[:-1]:
        target = target.setdefault(key, {})
    target[keys[-1]] = value
    return result


def _states_format(expr, data):
    """Ho tro States.Format('template', $.a, $.b) - du cho approval-workflow.json."""
    body = expr[len("States.Format("):-1]
    if not body.startswith("'"):
        raise ValueError(f"Unsupported intrinsic {expr}")
    # tim dau ' dong chuoi template (bo qua \' da escape)
    i = 1
    while True:
        j = body.index("'", i)
        if body[j - 1] != "\\":
            break
        i = j + 1
    template = body[1:j].replace("\\'", "'")
    args = [a.strip() for a in body[j + 1:].split(",") if a.strip()]
    values = []
    for path in args:
        value = get_path(data, path)
        if value is _MISSING:
            raise RuntimeError(f"States.Runtime: path {path} not found")
        values.append(str(value))
    if template.count("{}") != len(values):
        raise RuntimeError("States.IntrinsicFailure: argument count mismatch")
    for value in values:
        template = template.replace("{}", value, 1)
    return template


def resolve(template, data):
    """Xu ly cac key ket thuc bang '.$' trong Parameters / ResultSelector."""
    out = {}
    for key, value in template.items():
        if key.endswith(".$") and value.startswith("States.Format("):
            out[key[:-2]] = _states_format(value, data)
        elif key.endswith(".$"):
            resolved = get_path(data, value)
            if resolved is _MISSING:
                raise RuntimeError(f"States.Runtime: path {value} not found")
            out[key[:-2]] = resolved
        elif isinstance(value, dict):
            out[key] = resolve(value, data)
        else:
            out[key] = value
    return out


def eval_rule(rule, data):
    if "And" in rule:
        # danh gia tuan tu, dung som nhu AWS (de IsPresent bao ve cac phep so sanh sau)
        return all(eval_rule(r, data) for r in rule["And"])
    value = get_path(data, rule["Variable"])
    if "IsPresent" in rule:
        return (value is not _MISSING) == rule["IsPresent"]
    if value is _MISSING:
        raise RuntimeError(f"States.Runtime: {rule['Variable']} not found")
    if "IsString" in rule:
        return isinstance(value, str) == rule["IsString"]
    if "StringEquals" in rule:
        return isinstance(value, str) and value == rule["StringEquals"]
    if "NumericEquals" in rule:
        return isinstance(value, (int, float)) and not isinstance(value, bool) \
            and value == rule["NumericEquals"]
    raise ValueError(f"Unsupported choice rule {rule}")


def run(definition, input_data, lambdas, max_steps=50):
    """Chay state machine. lambdas: {"approval_handler": callable(payload) -> dict,
    "sns:publish": callable(params) -> dict (tuy chon)}.
    Tra ve dict: {"status": "SUCCEEDED"|"FAILED", "state": ten state cuoi, "path": [...],
                  "output": ..., "error": ...}"""
    data = copy.deepcopy(input_data)
    name = definition["StartAt"]
    path = []
    for _ in range(max_steps):
        path.append(name)
        state = definition["States"][name]
        kind = state["Type"]

        if kind == "Succeed":
            return {"status": "SUCCEEDED", "state": name, "path": path, "output": data}
        if kind == "Fail":
            return {"status": "FAILED", "state": name, "path": path,
                    "error": state.get("Error"), "cause": state.get("Cause"), "output": data}

        if kind == "Choice":
            name = next((c["Next"] for c in state["Choices"] if eval_rule(c, data)), None) \
                or state["Default"]
            continue

        if kind == "Task":
            resource = state["Resource"]
            if resource not in ("arn:aws:states:::lambda:invoke", "arn:aws:states:::sns:publish"):
                raise ValueError(f"Unsupported resource {resource}")
            try:
                params = resolve(state["Parameters"], data)
                if resource == "arn:aws:states:::sns:publish":
                    result = lambdas["sns:publish"](copy.deepcopy(params))
                else:
                    payload = lambdas[params["FunctionName"]](copy.deepcopy(params["Payload"]))
                    result = {"Payload": payload, "StatusCode": 200}
                if "ResultSelector" in state:
                    result = resolve(state["ResultSelector"], result)
                data = set_path(data, state.get("ResultPath", "$"), result)
                name = state["Next"]
            except Exception as error:  # tuong duong Catch States.ALL
                catcher = next((c for c in state.get("Catch", [])
                                if "States.ALL" in c["ErrorEquals"]), None)
                if catcher is None:
                    raise
                data = set_path(data, catcher.get("ResultPath", "$"),
                                {"Error": type(error).__name__, "Cause": str(error)})
                name = catcher["Next"]
            continue

        raise ValueError(f"Unsupported state type {kind}")
    raise RuntimeError("Too many steps")
