import json, os, time, decimal, boto3

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ.get("TABLE_NAME", "iot-agri-readings"))
cloudwatch = boto3.client("cloudwatch")  # <— required

def handler(event, context):
    try:
        if isinstance(event, str):
            event = json.loads(event)
        if isinstance(event, dict) and "soilMoisture" not in event and "message" in event:
            event = json.loads(event["message"])

        device_id = str(event.get("deviceId", "sim-001"))
        ts = str(event.get("ts", int(time.time() * 1000)))
        soil = float(event["soilMoisture"])
        temp = float(event["temperatureC"])
        hum  = float(event["humidity"])

        if not (0 <= soil <= 100): raise ValueError("soilMoisture out of range")
        if not (0 <= hum  <= 100): raise ValueError("humidity out of range")
        if not (-40 <= temp <= 85): raise ValueError("temperatureC out of range")

        table.put_item(Item={
            "deviceId": device_id,
            "ts": ts,
            "soilMoisture": decimal.Decimal(str(round(soil, 2))),
            "temperatureC": decimal.Decimal(str(round(temp, 2))),
            "humidity": decimal.Decimal(str(round(hum, 2)))
        })

        # >>> Publish custom metrics <<<
        cloudwatch.put_metric_data(
            Namespace="Agri/IoT",
            MetricData=[
                {"MetricName":"SoilMoisture","Value":soil,"Unit":"Percent",
                 "Dimensions":[{"Name":"deviceId","Value":device_id}]},
                {"MetricName":"TemperatureC","Value":temp,"Unit":"None",
                 "Dimensions":[{"Name":"deviceId","Value":device_id}]},
                {"MetricName":"Humidity","Value":hum,"Unit":"Percent",
                 "Dimensions":[{"Name":"deviceId","Value":device_id}]}
            ]
        )

        return {"ok": True, "deviceId": device_id, "ts": ts}
    except Exception as e:
        print("Error:", e)
        return {"ok": False, "error": str(e)}
