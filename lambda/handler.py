import json
import urllib.request
import boto3
import time
import os
import threading


TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
INSTANCE_ID = os.environ["INSTANCE_ID"]

MAX_ITERATIONS = 10

bedrock_client = boto3.client("bedrock-runtime")
ssm_client = boto3.client("ssm")


def send_message(chat_id, text):
    """Send a message to Telegram and return the message ID."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    response = urllib.request.urlopen(req)
    result = json.loads(response.read())
    return result["result"]["message_id"]


def send_message_plain(chat_id, text):
    """Send a plain text message without markdown parsing."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    payload = json.dumps({
        "chat_id": chat_id,
        "text": text
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    urllib.request.urlopen(req)


def edit_message(chat_id, message_id, text):
    """Edit an existing Telegram message to show progress."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/editMessageText"

    payload = json.dumps({
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
        "parse_mode": "Markdown"
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Failed to edit message: {e}")


def delete_message(chat_id, message_id):
    """Delete a Telegram message."""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/deleteMessage"

    payload = json.dumps({
        "chat_id": chat_id,
        "message_id": message_id
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        urllib.request.urlopen(req)
    except Exception as e:
        print(f"Failed to delete message: {e}")


def run_ssm_command(command):
    """Run a shell command on EC2 via SSM and return the output."""
    response = ssm_client.send_command(
        InstanceIds=[INSTANCE_ID],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [command]}
    )

    command_id = response["Command"]["CommandId"]

    for _ in range(15):
        time.sleep(2)

        result = ssm_client.get_command_invocation(
            CommandId=command_id,
            InstanceId=INSTANCE_ID
        )

        if result["Status"] in ["Success", "Failed", "Cancelled", "TimedOut"]:
            return {
                "status": result["Status"],
                "stdout": result.get("StandardOutputContent", ""),
                "stderr": result.get("StandardErrorContent", "")
            }

    return {
        "status": "Timeout",
        "stdout": "",
        "stderr": "SSM command timed out."
    }


def ask_claude(user_message, history):
    """
    Ask Claude what to do next based on the conversation history.
    Returns a JSON decision with command, reasoning, status, and optional reply.
    """

    history_text = ""
    for i, step in enumerate(history):
        history_text += f"""
Step {i + 1}:
Command: {step["command"]}
Output: {step["output"]}
SSM Status: {step["ssm_status"]}
"""

    prompt = f"""You are an AWS EC2 server control assistant.

The user sent this message:
{user_message}

Here is what has been done so far:
{history_text if history_text else "Nothing yet."}

Decide what to do next.

Rules:
- Never wrap commands in backticks or quotes
- Avoid destructive commands like rm -rf
- You can use pipes and chaining with && or |
- Look at previous steps to avoid repeating failed commands
- If a command failed, figure out why from the output and try a different approach
- When the task is fully complete, set status to completed and write a friendly plain English reply
- If the task cannot be completed after trying, set status to failed and explain why
- The reasoning field must be 30 words or less

Reply ONLY with valid JSON in exactly this format:

{{
    "command": "the shell command to run, or null if completed or failed",
    "reasoning": "why you chose this command in 30 words or less",
    "status": "in_progress | completed | failed",
    "reply": "friendly plain English message to send to the user, only required when status is completed or failed"
}}

Format the reply field using Telegram markdown:
- Use *text* for bold
- Use _text_ for italic
- Use `text` for inline code
- Do not use # headers
- Do not use ** double asterisks
"""

    response = bedrock_client.invoke_model(
        modelId="global.anthropic.claude-haiku-4-5-20251001-v1:0",
        body=json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 500,
            "temperature": 0,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        })
    )

    response_body = json.loads(response["body"].read())
    raw = response_body["content"][0]["text"].strip()

    # Strip markdown code blocks if Claude added them
    if raw.startswith("```"):
        raw = raw.replace("```json", "", 1)
        raw = raw.replace("```", "", 1)
        raw = raw.strip()

    print(f"Claude raw response: {repr(raw)}")

    return json.loads(raw)


def process_message(chat_id, user_text):
    """All processing logic runs here in a background thread."""

    # Send initial working message
    working_message_id = send_message(chat_id, "⏳ *Working on it...*")

    history = []
    progress_lines = []

    for iteration in range(MAX_ITERATIONS):

        print(f"Iteration {iteration + 1}")

        decision = ask_claude(user_text, history)

        status = decision.get("status")
        command = decision.get("command")
        reasoning = decision.get("reasoning", "")
        reply = decision.get("reply", "")

        print(f"Status: {status}")
        print(f"Command: {command}")
        print(f"Reasoning: {reasoning}")

        # Task is complete or failed
        if status in ["completed", "failed"]:
            delete_message(chat_id, working_message_id)
            try:
                send_message(chat_id, reply)
            except Exception:
                send_message_plain(chat_id, reply)
            return

        # No command returned
        if not command:
            delete_message(chat_id, working_message_id)
            send_message_plain(chat_id, "Something went wrong. Please try again.")
            return

        # Update progress message with current step
        progress_lines.append(f"Step {iteration + 1}: _{reasoning}_")
        progress_text = "⏳ *Working on it...*\n\n" + "\n".join(progress_lines)
        edit_message(chat_id, working_message_id, progress_text)

        # Run the command on EC2 via SSM
        result = run_ssm_command(command)

        print(f"SSM status: {result['status']}")
        print(f"SSM output: {result['stdout']}")

        # Add this step to history so Claude can reason about it
        history.append({
            "command": command,
            "output": result["stdout"] or result["stderr"],
            "ssm_status": result["status"]
        })

    # Max iterations reached without completion
    delete_message(chat_id, working_message_id)
    send_message_plain(chat_id, "I was unable to complete the task within 10 steps. Please try breaking it into smaller requests.")


def lambda_handler(event, context):
    """Main handler triggered by Telegram webhook."""

    body = json.loads(event["body"])
    message = body.get("message", {})
    chat_id = message.get("chat", {}).get("id")
    user_text = message.get("text", "").strip()

    if not chat_id or not user_text:
        return {"statusCode": 200, "body": "ok"}

    # Ignore bot commands like /start
    if user_text.startswith("/"):
        send_message(chat_id, "Send me a plain English command like: install selenium, check if nginx is running, show disk space.")
        return {"statusCode": 200, "body": "ok"}

    # Start processing in background thread so we return 200 immediately
    # This prevents Telegram from retrying the webhook due to slow response
    thread = threading.Thread(target=process_message, args=(chat_id, user_text))
    thread.start()
    thread.join(timeout=170)

    return {"statusCode": 200, "body": "ok"}
