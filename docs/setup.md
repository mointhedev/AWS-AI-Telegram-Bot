# Setup Guide

This guide walks you through setting up the AWS AI Telegram Bot from scratch.

---

## Prerequisites

- An AWS account with Free Tier or credits
- A Telegram bot token (create one via BotFather on Telegram)
- An EC2 instance running Ubuntu

---

## Step 1 - Create a Telegram Bot

1. Open Telegram and search for BotFather
2. Send /newbot and follow the instructions
3. Save the bot token you receive
4. In BotFather settings, restrict the bot to only work for you via the privacy settings

---

## Step 2 - Set Up EC2 with SSM

Your EC2 instance needs an IAM role to communicate with AWS Systems Manager.

1. Go to IAM and click Create role
2. Select AWS service as the trusted entity and choose EC2 as the use case
3. Search for and attach the AmazonSSMManagedInstanceCore policy
4. Name the role ec2-ssm-role and create it
5. Go to EC2, select your instance, click Actions > Security > Modify IAM role
6. Select ec2-ssm-role and click Update IAM role

Then SSH into your instance and install the SSM agent:

```bash
sudo snap install amazon-ssm-agent --classic
sudo systemctl enable amazon-ssm-agent
sudo systemctl start amazon-ssm-agent
```

---

## Step 3 - Create the Lambda Function

1. Go to AWS Lambda and click Create function
2. Choose Author from scratch
3. Name the function aws-ai-telegram-bot
4. Select Python 3.13 as the runtime
5. Under Advanced settings, enable Function URL and set Auth type to NONE
6. Click Create function
7. Paste the code from lambda/handler.py into the inline editor
8. Click Deploy

---

## Step 4 - Add IAM Permissions to Lambda

1. Go to your Lambda function and click the Configuration tab
2. Click Permissions and then click the role name to open IAM
3. Click Add permissions then Attach policies
4. Add the following policies:
   - AmazonBedrockFullAccess
   - AmazonSSMFullAccess
5. Save the changes

---

## Step 5 - Add Environment Variables to Lambda

1. Go to your Lambda function and click the Configuration tab
2. Click Environment variables and then Edit
3. Add the following variables:

| Key | Value |
|---|---|
| TELEGRAM_BOT_TOKEN | Your Telegram bot token |
| INSTANCE_ID | Your EC2 instance ID (e.g. i-0a1b2c3d4e5f) |

---

## Step 6 - Set Lambda Timeout

The default Lambda timeout is too short for multi-step tasks.

1. Go to your Lambda function and click the Configuration tab
2. Click General configuration and then Edit
3. Change the timeout to 3 minutes
4. Save

---

## Step 7 - Set the Telegram Webhook

Copy your Lambda function URL from the function page, then open this URL in your browser:

```
https://api.telegram.org/botYOUR_TOKEN/setWebhook?url=YOUR_LAMBDA_URL
```

You should see:

```json
{"ok": true, "result": true, "description": "Webhook was set"}
```

---

## Step 8 - Test the Bot

Open your Telegram bot and try these commands:

**Simple queries:**
- check cpu usage
- show disk space
- is my server healthy
- what linux version is installed

**Multi step tasks:**
- install selenium
- install requests and write a python script that fetches google.com and prints the status code then run it
- check if nginx is installed and if not install it and start it

The bot shows live progress updates as it works through each step.
