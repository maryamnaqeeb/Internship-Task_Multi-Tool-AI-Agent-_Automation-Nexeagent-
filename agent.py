import os
import json
import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from groq import Groq

# Rich components for beautiful UI
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.prompt import Prompt
from rich.live import Live
from rich.spinner import Spinner

# Console initialize karein
console = Console()

# .env file load karein
load_dotenv()

# Environment variable se key read karein
api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    console.print(Panel("[bold red]❌ Error: GROQ_API_KEY nahi mili! Apni .env file check karein.[/bold red]", title="Configuration Error"))
    exit()

# Client initialize karein
client = Groq(api_key=api_key)

SENDER_EMAIL = "maryamnaqeeb36@gmail.com"
APP_PASSWORD = ""  # Make sure yeh actual Gmail App Password ho

NOTES_FILE = "agent_notes.json"

# ============ TOOLS ============

def search_web(query):
    """Simulate web search"""
    results = {
        "ai trends": "AI is growing rapidly in 2026. LLMs, Autonomous Agents, and Advanced Automation are top trends.",
        "python": "Python remains the most popular programming language for AI development and data science.",
        "nexe-agent": "Nexe-Agent is an innovative AI-powered software solutions company based in Pakistan.",
    }
    
    for key in results:
        if key in query.lower():
            return results[key]
    return f"Search results for '{query}': Found general context and recent updates about {query} in latest news tech logs."

def save_note(title, content):
    """Save notes to JSON file"""
    notes = []
    if os.path.exists(NOTES_FILE):
        try:
            with open(NOTES_FILE, 'r') as f:
                notes = json.load(f)
        except json.JSONDecodeError:
            notes = []
    
    notes.append({
        "id": len(notes) + 1,
        "title": title,
        "content": content,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    
    with open(NOTES_FILE, 'w') as f:
        json.dump(notes, f, indent=2)
    
    return f"Note titled '{title}' has been successfully logged."

def send_email(to_email, subject, body):
    """Send email via Gmail"""
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
        return f"Email dispatched successfully to {to_email}."
    except Exception as e:
        return f"Failed to send email. Error detail: {str(e)}"

def get_notes():
    """Get all saved notes formatted nicely"""
    if not os.path.exists(NOTES_FILE):
        return "No notes are recorded in the directory yet."
    try:
        with open(NOTES_FILE, 'r') as f:
            notes = json.load(f)
        if not notes:
            return "The notes directory is currently empty."
        return json.dumps(notes, indent=2)
    except Exception:
        return "Could not read the notes directory file."

# ============ AI AGENT TOOLS DEFINITION ============

tools = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web for information",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Search query"}},
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "save_note",
            "description": "Save a note with title and content",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Note title"},
                    "content": {"type": "string", "description": "Note content"}
                },
                "required": ["title", "content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email",
            "parameters": {
                "type": "object",
                "properties": {
                    "to_email": {"type": "string", "description": "Recipient email"},
                    "subject": {"type": "string", "description": "Email subject"},
                    "body": {"type": "string", "description": "Email body"}
                },
                "required": ["to_email", "subject", "body"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_notes",
            "description": "Get all saved notes",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]

def run_tool(tool_name, tool_args):
    """Execute tool and return output"""
    if tool_name == "search_web":
        return search_web(tool_args["query"])
    elif tool_name == "save_note":
        return save_note(tool_args["title"], tool_args["content"])
    elif tool_name == "send_email":
        return send_email(tool_args["to_email"], tool_args["subject"], tool_args["body"])
    elif tool_name == "get_notes":
        return get_notes()

def display_notes_table(notes_json_str):
    """Prints saved notes inside a beautiful Rich Table"""
    try:
        notes = json.loads(notes_json_str)
        table = Table(title="📌 All Saved Notes", show_header=True, header_style="bold magenta", expand=True)
        table.add_column("ID", style="dim", width=6)
        table.add_column("Title", style="cyan", width=20)
        table.add_column("Content", style="green")
        table.add_column("Timestamp", style="yellow", width=18)
        
        for n in notes:
            table.add_row(str(n["id"]), n["title"], n["content"], n["timestamp"])
        console.print(table)
    except Exception:
        console.print(Panel(f"📝 {notes_json_str}", border_style="cyan"))

def run_agent(user_message):
    """Run the AI Agent with robust conversation state structure"""
    
    system_instruction = (
        "You are a helpful multi-tool AI assistant. When you need to perform an action, "
        "you MUST call the appropriate function using the tools schema provided. "
        "Do not answer with custom tags or plain text when a tool execution is required."
    )
    
    messages = [
        {"role": "system", "content": system_instruction},
        {"role": "user", "content": user_message}
    ]
    
    while True:
        with Live(Spinner("dots", text=Text("Agent is thinking...", style="bold deep_sky_blue1")), refresh_per_second=10) as live:
            try:
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                    max_tokens=1000,
                    temperature=0.2  # Thoda sa temperature badha diya taake loop structure stable rahe
                )
                live.stop()
            except Exception as e:
                live.stop()
                raise e
        
        response_message = response.choices[0].message
        
        # Scenario A: Model returns direct text or has completed the loop
        if not response_message.tool_calls:
            final_response = response_message.content
            if final_response:
                console.print(Panel(final_response, title="🤖 Nexe-Agent Response", border_style="deep_sky_blue1", padding=(1, 2)))
            return final_response
            
        # Scenario B: Model requests tool calling
        if response_message.tool_calls:
            # FIX HERE: History mein response_message ko sahi tareeqay se pass karna zaroori hai
            messages.append(response_message)
            
            for tool_call in response_message.tool_calls:
                tool_name = tool_call.function.name
                try:
                    tool_args = json.loads(tool_call.function.arguments)
                except Exception:
                    tool_args = {}
                
                console.print(f"[bold orange1]🛠️  System Call:[/bold orange1] Using tool [bold cyan]{tool_name}[/bold cyan]...")
                
                result = run_tool(tool_name, tool_args)
                
                if tool_name == "get_notes" and not str(result).startswith("No") and not str(result).startswith("Could"):
                    display_notes_table(result)
                    result_summary = "Notes retrieved and displayed successfully inside the table grid."
                else:
                    console.print(Panel(f"[bold green]Result:[/bold green] {result}", border_style="spring_green3"))
                    result_summary = result
                
                # Append tool response referencing the specific tool_call_id
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": tool_name,
                    "content": str(result_summary)
                })

# ============ MAIN SCREEN UI ============

welcome_text = Text()
welcome_text.append("🚀 Welcome to Nexe-Agent Multi-Tool AI Hub!\n", style="bold cyan")
welcome_text.append("\nAvailable System Capabilities:\n", style="bold white")
welcome_text.append(" • [bold green]search[/bold green] : Live Web Knowledge Simulation\n")
welcome_text.append(" • [bold green]note[/bold green]   : Instant Structured JSON Logging\n")
welcome_text.append(" • [bold green]email[/bold green]  : Automated Direct SMTP Mailer\n")
welcome_text.append(" • [bold green]notes[/bold green]  : Tabular Local Storage Viewer\n")
welcome_text.append("\nType [bold red]'quit'[/bold red] or [bold red]'exit'[/bold red] to close the agent pipeline safely.", style="italic dim")

console.print(Panel(welcome_text, title="🤖 CORE SYSTEM ONLINE", border_style="bold bright_blue", padding=(1, 2)))

while True:
    try:
        user_input = Prompt.ask("\n[bold violet]✨ You[/bold violet]")
        user_input = user_input.strip()
        
        if user_input.lower() in ["quit", "exit"]:
            console.print(Panel("[bold yellow]👋 System session ended. Goodbye![/bold yellow]", border_style="gold1"))
            break
        if not user_input:
            continue
            
        run_agent(user_input)
        
    except KeyboardInterrupt:
        console.print(Panel("\n[bold red]👋 Process interrupted by user. Shutting down system securely...[/bold red]", border_style="red"))
        break
    except Exception as e:
        console.print(Panel(f"[bold red]{str(e)}[/bold red]", title="❌ Live Stream Error", border_style="red"))
        