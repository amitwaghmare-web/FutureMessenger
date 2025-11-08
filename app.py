from flask import Flask, render_template, request, redirect, flash, url_for
from threading import Thread
import smtplib
import time
from datetime import datetime
import ssl
import os
from email.message import EmailMessage
from dotenv import load_dotenv  # ✅ to load environment variables

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your_secret_key_here')

scheduled_messages = []

# ✅ Email credentials (loaded securely)
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Upload folder setup
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def send_email(recipient, subject, body, attachment_path=None):
    context = ssl.create_default_context()
    msg = EmailMessage()
    msg['From'] = EMAIL_ADDRESS
    msg['To'] = recipient
    msg['Subject'] = subject
    msg.set_content(body)
    msg.add_alternative(f"<html><body><p>{body}</p></body></html>", subtype='html')

    if attachment_path:
        with open(attachment_path, 'rb') as f:
            file_data = f.read()
            file_name = os.path.basename(attachment_path)
            msg.add_attachment(file_data, maintype='application', subtype='octet-stream', filename=file_name)

    with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as server:
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)

def scheduler():
    while True:
        now = datetime.now()
        for item in scheduled_messages[:]:
            scheduled_time = datetime.strptime(item['datetime'], "%Y-%m-%dT%H:%M")
            if now >= scheduled_time:
                try:
                    send_email(item['email'], "Scheduled Message", item['message'], item.get('attachment'))
                    print(f"✅ Email sent to {item['email']}")
                    scheduled_messages.remove(item)
                    if item.get('attachment'):
                        os.remove(item['attachment'])  # Clean up file
                except Exception as e:
                    print(f"❌ Failed to send email to {item['email']}: {e}")
        time.sleep(30)

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        try:
            email = request.form['email']
            message = request.form['message']
            datetime_str = request.form['datetime']
            file = request.files.get('attachment')

            attachment_path = None
            if file and file.filename != '':
                attachment_path = os.path.join(UPLOAD_FOLDER, file.filename)
                file.save(attachment_path)

            scheduled_messages.append({
                'email': email,
                'message': message,
                'datetime': datetime_str,
                'attachment': attachment_path
            })

            flash('✅ Your message has been scheduled successfully!', 'success')
        except Exception as e:
            print("Error scheduling message:", e)
            flash('❌ Failed to schedule message. Please try again.', 'error')

        return redirect(url_for('index'))

    return render_template('index.html')

if __name__ == '__main__':
    Thread(target=scheduler, daemon=True).start()
    app.run(debug=False)
