# API Testing – Week 2

## 1. Testing Environment

| Property | Value |
|---|---|
| API Name | EquipmentBookingAPI |
| Region | us-east-1 |
| Stage | dev |
| Testing Method | Browser and JavaScript Fetch API |

## 2. Test Cases

### Test Case 1: Retrieve All Resources

- Method: GET
- Endpoint: `/resources`
- Expected HTTP Status: 200 OK
- Actual Result: Passed
- Description: The API successfully returned the available equipment and laboratory resources.

### Test Case 2: Retrieve Resource Details

- Method: GET
- Endpoint: `/resources/EQUIPMENT%23EQ001`
- Expected HTTP Status: 200 OK
- Actual Result: Passed
- Description: The API successfully retrieved the details of the requested resource.

### Test Case 3: Create a Booking

- Method: POST
- Endpoint: `/bookings`
- Expected HTTP Status: 201 Created
- Actual Result: Passed
- Description: A new booking was successfully created with PENDING status.

### Test Case 4: Prevent Duplicate Booking

- Method: POST
- Endpoint: `/bookings`
- Expected HTTP Status: 409 Conflict
- Actual Result: Passed
- Response Message: `This time slot is already booked`
- Description: The system rejected a booking request when the requested time slot was already reserved.

## 3. Test Summary

| Test Case | Expected Status | Result |
|---|---:|---|
| GET all resources | 200 | Passed |
| GET resource details | 200 | Passed |
| POST new booking | 201 | Passed |
| POST duplicate booking | 409 | Passed |

## 4. Conclusion

The API Gateway endpoints were tested successfully. The system can retrieve resources, create bookings, and prevent duplicate reservations for occupied time slots.
