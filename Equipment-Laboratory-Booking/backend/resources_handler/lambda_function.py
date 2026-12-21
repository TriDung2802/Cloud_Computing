import json
import os
import boto3
from decimal import Decimal
from urllib.parse import unquote
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["RESOURCES_TABLE"])

def decimal_to_number(value):
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    
    if isinstance(value, dict):
        return {
            key:decimal_to_number(item)
            for key,item in value.items()
        }
    
    if isinstance(value, list):
        return [decimal_to_number(item) for item in value]
    
    return value

def response(status_code,body):
    return{
        "statusCode":status_code,
        "headers":{
            "Content-Type":"application/json",
            "Access-Control-Allow-Origin":"*"
        },
        "body": json.dumps(decimal_to_number(body),ensure_ascii=False)
    }

def lambda_handler(event,context):
    print("API EVENT:", json.dumps(event))
    try:
        path_parameters = event.get("pathParameters") or {}
        resource_id = path_parameters.get("id")
        if resource_id:
            resource_id = unquote(resource_id)
        if resource_id:
            result = table.get_item(
                Key={"resourceId":resource_id}
            )
            item = result.get("Item")
            if not item:
                return response(404,{"message": "Resource not found"})
            
            return response(200, item)
        items = []
        scan_kwargs ={}
        while True:
            result = table.scan(**scan_kwargs)
            items.extend(result.get("Items",[]))
            if "LastEvaluatedKey" not in result:
                break
            
            scan_kwargs["ExclusiveStartKey"] = result["LastEvaluatedKey"]
        
        return response(
            200,
            {
                "count": len(items),
                "resources": items   
            }
        )
    except Exception as error:
        print("Error:", str(error))
        return response(
            500, 
            {
                "message":"Internal server error"
            }
        )
