<p align="center">
  <img src="https://img.shields.io/badge/AWS-IoT_Core-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white" alt="AWS IoT Core"/>
  <img src="https://img.shields.io/badge/AWS-Lambda-FF9900?style=for-the-badge&logo=awslambda&logoColor=white" alt="AWS Lambda"/>
  <img src="https://img.shields.io/badge/Amazon-DynamoDB-4053D6?style=for-the-badge&logo=amazondynamodb&logoColor=white" alt="DynamoDB"/>
  <img src="https://img.shields.io/badge/Amazon-CloudWatch-FF4F8B?style=for-the-badge&logo=amazoncloudwatch&logoColor=white" alt="CloudWatch"/>
  <img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
</p>

<h1 align="center">🌾 AWS IoT Smart Agriculture Platform</h1>

<p align="center">
  <strong>A serverless, end-to-end IoT pipeline for real-time agricultural sensor monitoring using AWS-managed services.</strong>
</p>

<p align="center">
  <em>Simulate field-deployed soil/climate sensors → Ingest via MQTT → Transform with Lambda → Store in DynamoDB → Visualise on CloudWatch Dashboards</em>
</p>

---

## 📐 Architecture

```
┌──────────────┐    MQTT/TLS     ┌──────────────┐   Topic Rule    ┌──────────────┐
│  IoT Device  │───────────────▶ │  AWS IoT     │ ──────────────▶ │  AWS Lambda  │
│  Simulator   │   (port 8883)   │  Core        │  (SQL filter)   │  Function    │
│  (Python)    │                 │              │                 │              │
└──────────────┘                 └──────────────┘                 └──────┬───────┘
                                                                        │
                                                          ┌─────────────┼─────────────┐
                                                          │             │             │
                                                          ▼             ▼             ▼
                                                   ┌───────────┐ ┌───────────┐ ┌──────────────┐
                                                   │ DynamoDB  │ │CloudWatch │ │  CloudWatch  │
                                                   │ Table     │ │ Metrics   │ │  Dashboard   │
                                                   └───────────┘ └───────────┘ └──────────────┘
```

**Data Flow:**
1. The **Simulator** generates randomised soil-moisture, temperature, and humidity readings every 5 seconds.
2. Readings are published over **MQTT + TLS** to the `agri/sensors` topic on **AWS IoT Core**.
3. An **IoT Topic Rule** (`SELECT * FROM 'agri/sensors'`) triggers the **Lambda function**.
4. The Lambda function **validates**, **persists** the reading to **DynamoDB**, and **publishes custom metrics** to **CloudWatch**.
5. A **CloudWatch Dashboard** provides real-time graphing of all three telemetry channels.

---

## 📁 Monorepo Structure

```
AWS-PROJECT/
│
├── 📂 Simulator/               # Edge-side device simulator
│   ├── simulator.py            # MQTT client — generates & publishes sensor payloads
│   ├── requirements.txt        # Python deps (paho-mqtt==1.6.1)
│   ├── AmazonRootCA1.pem       # AWS root CA certificate
│   ├── cert.pem                # Device X.509 certificate
│   └── private.key             # Device private key
│
├── 📂 Lambda/                  # Cloud-side processing function
│   ├── lambda_function.py      # Handler — validate → DynamoDB + CloudWatch
│   ├── lambda.zip              # Deployment package (pre-built)
│   ├── event.json              # Sample test event for local invoke
│   ├── cert.json               # IoT certificate registration output
│   ├── cert.pem                # Certificate (copy for provisioning scripts)
│   ├── private.key             # Private key (copy for provisioning scripts)
│   ├── public.key              # Public key
│   ├── iot-sim-policy.json     # IoT device policy (Publish/Connect/Subscribe/Receive)
│   ├── topic-rule.json         # IoT Topic Rule definition (SQL + Lambda action)
│   ├── trust-policy.json       # IAM trust policy for Lambda execution role
│   ├── cw-putmetrics.json      # IAM inline policy — CloudWatch PutMetricData
│   └── out.json                # Misc CLI output
│
├── 📂 Infra/                   # Infrastructure-as-config artefacts
│   └── dashboard.json          # CloudWatch Dashboard body (JSON widget definition)
│
├── 📂 Docs/                    # Documentation & supplementary material (empty — reserved)
│
└── 📄 README.md                # ← You are here
```

---

## 🛠️ AWS Services Used

| Service | Purpose | Key Config |
|---|---|---|
| **AWS IoT Core** | Managed MQTT broker with mutual-TLS auth | Endpoint: `*.iot.ap-south-1.amazonaws.com` |
| **IoT Topic Rules** | SQL-based event routing | `SELECT * FROM 'agri/sensors'` → Lambda |
| **AWS Lambda** | Serverless data transform & persistence | Python 3.9+, 128 MB, 10 s timeout |
| **Amazon DynamoDB** | NoSQL storage for time-series readings | Table: `iot-agri-readings`, PK: `deviceId`, SK: `ts` |
| **Amazon CloudWatch** | Custom metric publication & dashboarding | Namespace: `Agri/IoT`, Metrics: 3 |
| **AWS IAM** | Least-privilege roles & policies | Lambda exec role + IoT device policy |

---

## ⚙️ Prerequisites

| Requirement | Version / Notes |
|---|---|
| **AWS CLI v2** | Configured with `ap-south-1` region |
| **Python** | 3.9 or higher |
| **pip** | Latest stable |
| **AWS Account** | With IoT Core, Lambda, DynamoDB, CloudWatch access |

---

## 🚀 Deployment Guide

### 1 — Create the DynamoDB Table

```bash
aws dynamodb create-table \
  --table-name iot-agri-readings \
  --attribute-definitions \
      AttributeName=deviceId,AttributeType=S \
      AttributeName=ts,AttributeType=S \
  --key-schema \
      AttributeName=deviceId,KeyType=HASH \
      AttributeName=ts,KeyType=RANGE \
  --billing-mode PAY_PER_REQUEST \
  --region ap-south-1
```

### 2 — Create the Lambda Execution Role

```bash
# Create the role
aws iam create-role \
  --role-name iot-agri-lambda-role \
  --assume-role-policy-document file://Lambda/trust-policy.json

# Attach managed policies
aws iam attach-role-policy \
  --role-name iot-agri-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

aws iam attach-role-policy \
  --role-name iot-agri-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess

# Attach inline CloudWatch policy
aws iam put-role-policy \
  --role-name iot-agri-lambda-role \
  --policy-name cw-put-metrics \
  --policy-document file://Lambda/cw-putmetrics.json
```

### 3 — Deploy the Lambda Function

```bash
# Package (if not already zipped)
cd Lambda && zip lambda.zip lambda_function.py && cd ..

# Create function
aws lambda create-function \
  --function-name iot-agri-transform \
  --runtime python3.9 \
  --handler lambda_function.handler \
  --role arn:aws:iam::<ACCOUNT_ID>:role/iot-agri-lambda-role \
  --zip-file fileb://Lambda/lambda.zip \
  --environment Variables="{TABLE_NAME=iot-agri-readings}" \
  --timeout 10 \
  --memory-size 128 \
  --region ap-south-1
```

### 4 — Register the IoT Thing & Certificate

```bash
# Create the IoT Thing
aws iot create-thing --thing-name agri-sim-001

# Register the certificate
aws iot register-certificate-without-ca \
  --certificate-pem file://Lambda/cert.pem \
  --status ACTIVE

# Create & attach the device policy
aws iot create-policy \
  --policy-name iot-agri-sim-policy \
  --policy-document file://Lambda/iot-sim-policy.json

aws iot attach-policy \
  --policy-name iot-agri-sim-policy \
  --target <CERTIFICATE_ARN>

aws iot attach-thing-principal \
  --thing-name agri-sim-001 \
  --principal <CERTIFICATE_ARN>
```

### 5 — Create the IoT Topic Rule

```bash
# Grant IoT permission to invoke Lambda
aws lambda add-permission \
  --function-name iot-agri-transform \
  --statement-id iot-rule-invoke \
  --action lambda:InvokeFunction \
  --principal iot.amazonaws.com

# Create the rule
aws iot create-topic-rule \
  --rule-name agri_sensor_rule \
  --topic-rule-payload file://Lambda/topic-rule.json
```

### 6 — Create the CloudWatch Dashboard

```bash
aws cloudwatch put-dashboard \
  --dashboard-name AgriIoT-Monitor \
  --dashboard-body file://Infra/dashboard.json
```

---

## 🏃 Running the Simulator

```bash
# Install dependencies
cd Simulator
pip install -r requirements.txt

# Set your IoT Core endpoint
#   Find it:  aws iot describe-endpoint --endpoint-type iot:Data-ATS
export IOT_ENDPOINT="<your-endpoint>.iot.ap-south-1.amazonaws.com"

# Start the simulator (publishes every 5 seconds)
python simulator.py
```

**Expected output:**

```
Connecting to: <endpoint>.iot.ap-south-1.amazonaws.com
on_connect rc: 0
Connected. Publishing...
publish rc: 0 payload: {'deviceId': 'agri-sim-001', 'ts': 1730860012345, 'soilMoisture': 42.17, 'temperatureC': 28.34, 'humidity': 58.91}
publish rc: 0 payload: {'deviceId': 'agri-sim-001', 'ts': 1730860017345, 'soilMoisture': 39.55, ...}
...
```

---

## 🧪 Local Testing (Lambda)

You can invoke the Lambda function locally using the provided sample event:

```bash
# Using AWS CLI
aws lambda invoke \
  --function-name iot-agri-transform \
  --payload file://Lambda/event.json \
  --cli-binary-format raw-in-base64-out \
  response.json

cat response.json
# {"ok": true, "deviceId": "sim-001", "ts": "1730860000000"}
```

**Sample event payload** (`Lambda/event.json`):

```json
{
  "deviceId": "sim-001",
  "ts": 1730860000000,
  "soilMoisture": 45.2,
  "temperatureC": 27.9,
  "humidity": 61.5
}
```

---

## 📊 Telemetry Schema

Every MQTT message and DynamoDB record follows this schema:

| Field | Type | Range | Description |
|---|---|---|---|
| `deviceId` | `String` | — | Unique device identifier (e.g. `agri-sim-001`) |
| `ts` | `Number` | — | Unix timestamp in milliseconds |
| `soilMoisture` | `Float` | `0 – 100` % | Volumetric soil water content |
| `temperatureC` | `Float` | `−40 – 85` °C | Ambient / soil temperature |
| `humidity` | `Float` | `0 – 100` % | Relative air humidity |

---

## 🔒 Security Considerations

> [!CAUTION]
> **The `iot-agri-user_accessKeys.csv` file contains AWS IAM access keys.** This file should **never** be committed to a public repository. Add it to `.gitignore` immediately.

### Recommended `.gitignore`

```gitignore
# Secrets & credentials
iot-agri-user_accessKeys.csv
*.key
*.pem

# Lambda build artefacts
Lambda/lambda.zip
Lambda/out.json

# OS / IDE
.DS_Store
__pycache__/
.env
```

### Security best practices applied

- **Mutual TLS** — Device ↔ IoT Core communication uses X.509 certificate-based authentication.
- **Least privilege** — IoT device policy restricts actions to `Publish`, `Connect`, `Subscribe`, `Receive` on specific topics only.
- **Lambda role scoping** — CloudWatch `PutMetricData` is conditioned on `Agri/IoT` namespace only.
- **Input validation** — Lambda function validates all sensor readings are within physical bounds before persisting.

---

## 📈 CloudWatch Metrics Reference

The Lambda function publishes three custom metrics under the **`Agri/IoT`** namespace:

| Metric Name | Unit | Dimension |
|---|---|---|
| `SoilMoisture` | Percent | `deviceId` |
| `TemperatureC` | None | `deviceId` |
| `Humidity` | Percent | `deviceId` |

**Dashboard location:** `CloudWatch → Dashboards → AgriIoT-Monitor`

---

## 🗂️ IAM Policies Summary

| Policy File | Attached To | Grants |
|---|---|---|
| `trust-policy.json` | Lambda execution role | Allows Lambda service to assume the role |
| `cw-putmetrics.json` | Lambda execution role (inline) | `cloudwatch:PutMetricData` scoped to `Agri/IoT` namespace |
| `iot-sim-policy.json` | IoT device certificate | `iot:Publish`, `Connect`, `Subscribe`, `Receive` on `agri/*` |

---

## 📌 Region & Account

| Parameter | Value |
|---|---|
| **AWS Region** | `ap-south-1` (Mumbai) |
| **Lambda Function** | `iot-agri-transform` |
| **DynamoDB Table** | `iot-agri-readings` |
| **IoT Thing** | `agri-sim-001` |
| **MQTT Topic** | `agri/sensors` |
| **CloudWatch Namespace** | `Agri/IoT` |

---

## 🧹 Cleanup

To tear down all resources and avoid ongoing charges:

```bash
# 1. Delete CloudWatch Dashboard
aws cloudwatch delete-dashboards --dashboard-names AgriIoT-Monitor

# 2. Delete IoT Topic Rule
aws iot delete-topic-rule --rule-name agri_sensor_rule

# 3. Delete Lambda Function
aws lambda delete-function --function-name iot-agri-transform

# 4. Delete DynamoDB Table
aws dynamodb delete-table --table-name iot-agri-readings

# 5. Detach & delete IAM policies + role
aws iam detach-role-policy --role-name iot-agri-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole
aws iam detach-role-policy --role-name iot-agri-lambda-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonDynamoDBFullAccess
aws iam delete-role-policy --role-name iot-agri-lambda-role --policy-name cw-put-metrics
aws iam delete-role --role-name iot-agri-lambda-role

# 6. Delete IoT Thing, certificate, and policy
aws iot detach-thing-principal --thing-name agri-sim-001 --principal <CERT_ARN>
aws iot detach-policy --policy-name iot-agri-sim-policy --target <CERT_ARN>
aws iot update-certificate --certificate-id <CERT_ID> --new-status INACTIVE
aws iot delete-certificate --certificate-id <CERT_ID>
aws iot delete-policy --policy-name iot-agri-sim-policy
aws iot delete-thing --thing-name agri-sim-001
```

---

## 📝 License

This project is developed for educational and research purposes.

---

<p align="center">
  Built with ☁️ on <strong>AWS</strong> | Developed by <strong>Parth</strong>
</p>
