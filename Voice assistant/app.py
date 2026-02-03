from flask import Flask, render_template, request, jsonify
from datetime import datetime
import mysql.connector
import wikipedia
from duckduckgo_search import DDGS
from flask import redirect #admin panel



app = Flask(__name__)

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="aura_ai"
)

def get_cursor():
    return db.cursor(buffered=True)


@app.route('/')
def index():
    return render_template("index.html")


def classify_command(command):
    question_words = ["what is", "who is", "tell me about", "define", "explain"]
    
    if "add subject" in command or "show my subjects" in command:
        return "student"
    
    if any(q in command for q in question_words):
        return "knowledge"
    
    return "general"



def save_log(command, response):
    cursor = get_cursor()
    cursor.execute(
        "INSERT INTO voice_logs (user_id, command, response) VALUES (%s, %s, %s)",
        (1, command, response)
    )
    db.commit()


def web_search(query):
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=1))
            if results and "body" in results[0]:
                return results[0]["body"]
        return None
    except Exception as e:
        print("WEB SEARCH ERROR:", e)
        return None



@app.route('/process', methods=['POST'])
def process_command():
    try:
        data = request.get_json(force=True)
        command = data.get("command", "").lower()
        cursor = get_cursor()

        # 🔒 DEFAULT RESPONSE (CRITICAL)
        response = "Sorry, I could not understand that."

        category = classify_command(command)

        # ===============================
        # 1️⃣ STUDENT MODE
        # ===============================
        if category == "student":
            if "add subject" in command:
                subject = command.replace("add subject", "").strip()
                if subject:
                    cursor.execute(
                        "INSERT INTO subjects (user_id, subject_name) VALUES (%s, %s)",
                        (1, subject)
                    )
                    db.commit()
                    response = f"Subject {subject} added successfully."
                else:
                    response = "Please say the subject name."

            elif "show my subjects" in command:
                cursor.execute(
                    "SELECT subject_name FROM subjects WHERE user_id = %s",
                    (1,)
                )
                subjects = cursor.fetchall()
                if subjects:
                    response = "Your subjects are " + ", ".join([s[0] for s in subjects])
                else:
                    response = "You have not added any subjects yet."

        # ===============================
        # 2️⃣ STATIC SYSTEM COMMANDS
        # ===============================
        elif "time" in command:
            response = "The current time is " + datetime.now().strftime("%I:%M %p")

        elif "date" in command:
            response = "Today is " + datetime.now().strftime("%A, %d %B %Y")

        elif "your name" in command:
            response = "My name is Aura, your intelligent voice assistant."

        # ===============================
        # 3️⃣ DYNAMIC DATABASE COMMANDS
        # ===============================
        else:
            cursor.execute(
                "SELECT response FROM dynamic_commands WHERE trigger_phrase LIKE %s",
                ('%' + command + '%',)
            )
            result = cursor.fetchone()

            if result:
                response = result[0]

            # ===============================
            # 4️⃣ KNOWLEDGE (WIKI → WEB)
            # ===============================
            elif category == "knowledge":
                try:
                    import wikipedia
                    wikipedia.set_lang("en")

                    query = command
                    for w in ["what is", "who is", "tell me about", "explain"]:
                        query = query.replace(w, "")
                    query = query.strip()

                    response = wikipedia.summary(query, sentences=2)

                except Exception as e:
                    print("WIKI ERROR:", e)

                    # 🌍 FINAL FALLBACK
                    web_result = web_search(command)
                    if web_result:
                        response = "According to web search, " + web_result
                    else:
                        response = "I could not fetch information right now."

        save_log(command, response)
        return jsonify({"response": response})

    except Exception as e:
        print("FATAL ERROR:", e)
        return jsonify({"response": "Internal server error"}), 500


# admin panel

@app.route("/admin")
def admin():
    cursor = get_cursor()
    cursor.execute("SELECT * FROM dynamic_commands")
    commands = cursor.fetchall()
    return render_template("admin.html", commands=commands)


@app.route("/add-command", methods=["POST"])
def add_command():
    trigger = request.form["trigger"]
    response = request.form["response"]

    cursor = get_cursor()
    cursor.execute(
        "INSERT INTO dynamic_commands (trigger_phrase, response) VALUES (%s, %s)",
        (trigger.lower(), response)
    )
    db.commit()
    return redirect("/admin")


@app.route("/delete-command/<int:id>")
def delete_command(id):
    cursor = get_cursor()
    cursor.execute("DELETE FROM dynamic_commands WHERE id=%s", (id,))
    db.commit()
    return redirect("/admin")


@app.route("/update-command/<int:id>", methods=["POST"])
def update_command(id):
    trigger = request.form["trigger"]
    response = request.form["response"]

    cursor = get_cursor()
    cursor.execute(
        "UPDATE dynamic_commands SET trigger_phrase=%s, response=%s WHERE id=%s",
        (trigger.lower(), response, id)
    )
    db.commit()
    return redirect("/admin")
   
   

if __name__ == "__main__":
    app.run(debug=True)
