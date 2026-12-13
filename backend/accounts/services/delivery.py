"""Send one-time codes and links by email or SMS."""

from notifications.clients.email import send_email
from notifications.clients.sms import send_sms

PURPOSE_TEXT = {
    "login": "sign in to",
    "invite": "finish setting up your account on",
    "reset": "reset your password on",
    "contact_change": "confirm your new contact details on",
}


def send_code(channel: str, destination: str, code: str, purpose: str, household: str) -> None:
    action = PURPOSE_TEXT.get(purpose, "continue on")
    text = f"{code} is your code to {action} {household}. It expires in 10 minutes."
    if channel == "sms":
        send_sms(destination, text)
    else:
        send_email(destination, f"{household}: your code is {code}", text + "\n\nIf this wasn't you, ignore this.")


def send_link(channel: str, destination: str, subject: str, text: str) -> None:
    if channel == "sms":
        send_sms(destination, text)
    else:
        send_email(destination, subject, text)
