import json, ssl, time, random, os, threading
import paho.mqtt.client as mqtt

IOT_ENDPOINT = os.environ.get("IOT_ENDPOINT")  # a21gih0lxjk2jh-ats.iot.ap-south-1.amazonaws.com
TOPIC = "agri/sensors"
CLIENT_ID = "agri-sim-001"

BASE = os.path.dirname(os.path.abspath(__file__))
CA    = os.path.join(BASE, "AmazonRootCA1.pem")
CERT  = os.path.join(BASE, "cert.pem")
KEY   = os.path.join(BASE, "private.key")

connected = threading.Event()

def on_connect(client, userdata, flags, rc, properties=None):
    print("on_connect rc:", rc)
    if rc == 0:
        connected.set()            # success
    else:
        # rc != 0 means broker rejected connection
        # Keep it printed so we can diagnose (5 = Not authorized, etc.)
        pass

def on_disconnect(client, userdata, rc, properties=None):
    print("on_disconnect rc:", rc)

def gen_payload():
    return {
        "deviceId": CLIENT_ID,
        "ts": int(time.time() * 1000),
        "soilMoisture": round(random.uniform(30, 55), 2),
        "temperatureC": round(random.uniform(20, 34), 2),
        "humidity": round(random.uniform(45, 70), 2)
    }

def main():
    if not IOT_ENDPOINT:
        raise SystemExit("Set IOT_ENDPOINT env var")

    client = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv311)
    client.enable_logger()  # print detailed paho logs
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    client.tls_set(
        ca_certs=CA,
        certfile=CERT,
        keyfile=KEY,
        cert_reqs=ssl.CERT_REQUIRED,
        tls_version=ssl.PROTOCOL_TLS_CLIENT
    )
    client.tls_insecure_set(False)

    # Start network loop and connect
    client.loop_start()
    print("Connecting to:", IOT_ENDPOINT)
    client.connect(IOT_ENDPOINT, 8883, keepalive=60)

    # Wait for connect (10s timeout)
    if not connected.wait(timeout=10):
        raise SystemExit("Failed to connect within 10s (check certs/policy/endpoint).")

    print("Connected. Publishing...")
    try:
        while True:
            payload = gen_payload()
            # qos 0 is fine; paho returns MQTT_ERR_SUCCESS (0) on success
            rc, mid = client.publish(TOPIC, json.dumps(payload), qos=0)
            print("publish rc:", rc, "payload:", payload)
            time.sleep(5)
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
