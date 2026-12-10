import json
import os
import boto3
import uuid 
from datetime import datetime, timezone, timedelta

dynamodb = boto3.resource("dynamodb")
booking_table = dynamodb.Table(os.environ["BOOKINGS_TABLE"])
slots_table = dynamodb.Table(os.environ["BOOKING_SLOTS_TABLE"])
resources_table = dynamodb.Table(os.environ["RESOURCES_TABLE"])

def response (status_code,body):
    return{
        "statusCode": status_code,
        "headers": {
            "content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body, ensure_ascii=False)
    }

def lambda_handler(event, context):
    try:
        body = event.get("body")
        if isinstance(body, str):
            body = json.loads(body)
        elif body is None:
            body = event
        
        student_id = body.get("studentId")
        resource_id = body.get("resourceId")
        start_time = body.get("startTime")
        end_time = body.get("endTime")

        if not all([student_id, resource_id, start_time, end_time]):
            return response(400, {"message": "Missing required fields"})

        start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
        if start.tzinfo is None or end.tzinfo is None:
            return response(400, {"message": "Timestamps must include timezone"})
        
        if end <= start:
            return response(400, {"message": "End time must be after start time"})
        
        if start.minute != 0 or start.second != 0 or start.microsecond !=0:
            return response(400, {"message": "Start time must be on the hour"})
        
        if end.minute != 0 or end.second != 0 or end.microsecond !=0:
            return response(400, {"message": "End time must be on the hour"})
        
        start = start.astimezone(timezone.utc)
        end = end.astimezone(timezone.utc)
        if start <= datetime.now(timezone.utc):
            return response(400, {"message": "Booking must be in the future"})
        
        resource_result = resources_table.get_item(Key = {"resourceId": resource_id})
        resource = resource_result.get("Item")
        if not resource:
            return response(404, {"message": "Resource not found"})
        
        if resource.get("status") != "AVAILABLE":
            return response(409, {"message": "Resource is not available"})

        slots = []
        current = start
        while current < end:
            slots.append(current.strftime("%Y-%m-%dT%H:%M:%SZ"))
            current += timedelta(hours = 1)
        
        booking_id = str(uuid.uuid4())
        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        booking_item = {
            "bookingId": booking_id,
            "studentId": student_id,
            "resourceId": resource_id,
            "resourceType": resource.get("resourceType"),
            "startTime": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endTime": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "status": "PENDING",
            "createdAt": created_at
        }

        transaction_items = [
            {
                "Put":{
                    "TableName": os.environ["BOOKINGS_TABLE"],
                    "Item": booking_item
                }
            }
        ]
        
        for slot in slots:
            transaction_items.append({
                "Put": {
                    "TableName": os.environ["BOOKING_SLOTS_TABLE"],
                    "Item": {
                        "resourceId": resource_id,
                        "slotStart": slot,
                        "bookingId": booking_id,
                    },
                    "ConditionExpression": "attribute_not_exists(resourceId)"
                }
            })
            
        dynamodb.meta.client.transact_write_items(TransactItems = transaction_items)
        return response (201, {
            "message": "Booking created successfully",
            "booking": booking_item,
            "reservedSlots": slots
        })
    
    except dynamodb.meta.client.exceptions.TransactionCanceledException:
        return response(409, {
            "message": "This time slot is already booked"
        })
    
    except Exception as error:
        print("Error:", str(error))
        return response(500, {"message": "Internal server error"})
        

