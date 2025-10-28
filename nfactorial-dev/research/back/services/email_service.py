import html
import os

import urllib
import resend 
import markdown 
from markdown.extensions import fenced_code  
from markdown.extensions import attr_list     
from markdown.extensions import tables       
from markdown.extensions import smarty       
from core.config import config
from models import YoutubeVideo, Budget, Call

def send_completion_email(user_email: str, agent_name: str, agent_id: str, workspace_id: str, user_question: str, ai_response: str, eta_ai: str, eta_human: str):
    chat_url = f"{config.FRONTEND_URL}/agent/{agent_id}/chat/{workspace_id}"
    
    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(chat_url)}"
    
    md = markdown.Markdown(extensions=[
        'fenced_code',      # Support ```code blocks```
        'tables',          # Support tables
        'smarty',         # Smart typography
        'attr_list',      # Support for attributes
        'md_in_html',     # Allow markdown inside HTML
        'sane_lists',     # Better list handling
        'nl2br',          # Convert newlines to <br>
    ])
    
    html_content = md.convert(ai_response)  
    
    with open(os.path.join(os.path.dirname(__file__), 'email_template.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${user_question}', user_question)
        email_template = email_template.replace('${marked(ai_response)}', html_content)
        email_template = email_template.replace('${eta_ai}', str(eta_ai))
        email_template = email_template.replace('${eta_human}', eta_human)

    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": f"Agent {agent_name} has answered your question!",
        "html": email_template,
    }

    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")


def send_report_email(user_email: str,file_name: str,status:str):
    pitch_url = f"{config.FRONTEND_URL}/pitch"

    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(pitch_url)}"

    md = markdown.Markdown(extensions=[
        'fenced_code',  # Support ```code blocks```
        'tables',  # Support tables
        'smarty',  # Smart typography
        'attr_list',  # Support for attributes
        'md_in_html',  # Allow markdown inside HTML
        'sane_lists',  # Better list handling
        'nl2br',  # Convert newlines to <br>
    ])


    with open(os.path.join(os.path.dirname(__file__), 'email_report.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${file_name}', file_name)
        email_template = email_template.replace('${status}', status)

    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": status,
        "html": email_template,
    }

    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")

def send_audit_email(user_email: str,file_name: str,status:str):
    pitch_url = f"{config.FRONTEND_URL}/pitch"

    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(pitch_url)}"

    md = markdown.Markdown(extensions=[
        'fenced_code',  # Support ```code blocks```
        'tables',  # Support tables
        'smarty',  # Smart typography
        'attr_list',  # Support for attributes
        'md_in_html',  # Allow markdown inside HTML
        'sane_lists',  # Better list handling
        'nl2br',  # Convert newlines to <br>
    ])


    with open(os.path.join(os.path.dirname(__file__), 'email_audit.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${file_name}', file_name)
        email_template = email_template.replace('${status}', status)

    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": status,
        "html": email_template,
    }

    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")

def send_nuggets_email(video: YoutubeVideo):
    user_email = video.user.email
    
    video_url = f"{config.FRONTEND_URL}/youtube"
    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(video_url)}"
    status = "Nuggets are ready!"
    
    # Generate nuggets HTML content
    nuggets_html = []
    for nugget in video.nuggets:
        nugget_html = f'''
        <div style="background-color: hsl(228, 30%, 13%); padding: 16px; margin-bottom: 16px; border-radius: 8px; border: 1px solid hsl(228, 30%, 20%);">
            <div style="color: hsl(228, 5%, 90%); margin-bottom: 8px; font-size: 14px; line-height: 1.5;">
                {markdown.markdown(nugget.text)}
            </div>
        </div>
        '''
        nuggets_html.append(nugget_html)
    
    nuggets_content = "\n".join(nuggets_html)
    
    with open(os.path.join(os.path.dirname(__file__), 'email_nuggets.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${file_name}', video.title)
        email_template = email_template.replace('${status}', status)
        email_template = email_template.replace('${nuggets_content}', nuggets_content)
    
    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": status,
        "html": email_template,
    }
    
    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")


def send_budget_email(budget: Budget, insights: str):
    
    user_email = budget.user.email
    
    budget_url = f"{config.FRONTEND_URL}/budget/{budget.id}"

    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(budget_url)}"

    status = "Your Budget is Ready!"

    with open(os.path.join(os.path.dirname(__file__), 'email_budget.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${insights}', insights)
        email_template = email_template.replace('${status}', status)

    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": status,
        "html": email_template,
    }

    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")        


def send_calls_email(call: Call, status: str):
    
    user_email = call.user.email
    
    budget_url = f"{config.FRONTEND_URL}/calls/{call.id}"

    redirect_url = f"{config.BACKEND_URL}/redirect?to={urllib.parse.quote(budget_url)}"

    with open(os.path.join(os.path.dirname(__file__), 'email_calls.html'), 'r') as file:
        email_template = file.read()
        email_template = email_template.replace('${redirect_url}', redirect_url)
        email_template = email_template.replace('${status}', status)

    params: resend.Emails.SendParams = {
        "from": "Research nFactorial <research@nfactorial.dev>",
        "to": [user_email],
        "subject": status,
        "html": email_template,
    }

    try:
        resend.Emails.send(params)
        print("Completion email sent.")
    except Exception as e:
        print(f"Failed to send completion email: {e}")   