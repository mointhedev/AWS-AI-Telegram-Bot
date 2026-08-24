# AWS AI Telegram Bot

A Telegram bot that controls your AWS EC2 server using plain English commands powered by Claude AI on Amazon Bedrock. No SSH, no terminal, just a message.

---

## What It Does

Send a natural language message to the bot and it will:

1. Forward your message to Claude Haiku 4.5 on Amazon Bedrock
2. Claude decides what Linux command to run
3. AWS Lambda runs the command on EC2 via AWS Systems Manager without SSH or stored keys
4. If the command fails, Claude figures out why and tries a different approach
5. The loop continues up to 10 iterations until the task is complete
6. Claude summarizes the final result in plain English and the bot replies

Progress updates appear live in the chat so you can see what the bot is doing at each step.

---

## Architecture

![Architecture Diagram](architecture/diagram.png)

---

## Example Conversations

**Simple query:**
User: is my server healthy?
Bot: Yes, your server is healthy! CPU is low, memory is at 41%, disk is at 49% used, and no failed services detected.

**Multi step task:**
User: install requests, write a python script that fetches google.com and prints the status code, then run it
Bot: Status code is 200 — Google is reachable from your EC2 instance.

**Web scraping:**
User: write a python script that fetches the top 10 stories from hacker news and run it
Bot: Returns live Hacker News headlines scraped in real time.

---

## Tech Stack

- AWS Lambda
- Amazon Bedrock
- Claude Haiku 4.5
- AWS Systems Manager (SSM)
- AWS EC2
- Telegram Bot API
- Python 3.13

---

## Environment Variables

Configure these in your Lambda function under Configuration > Environment variables:

| Variable | Description |
|---|---|
| TELEGRAM_BOT_TOKEN | Your Telegram bot token from BotFather |
| INSTANCE_ID | The EC2 instance ID to control |

---

## Setup

See [docs/setup.md](docs/setup.md) for full step by step setup instructions.

---

## Project Structure

```
aws-ai-telegram-bot/
├── README.md
├── lambda/
│   └── handler.py
├── architecture/
│   └── diagram.png
└── docs/
    └── setup.md
```
