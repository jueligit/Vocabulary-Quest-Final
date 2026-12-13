"""
Name: Julia Ueligitone
Course: CIS 117
Assignment: Vocabulary Quest Application
Description: A desktop vocabulary learning application created with Tkinter,the Gemini API, the SQLite 
database. This application allows the user to choose a language and topic that will generate 10 beginner friendly
vocabulary words with the english translation and a simple sentence using the word. The user will be able
to take a 5 question multiple choice quiz based on the generated vocabulary words and once complete will
output a score, phrase, and allow for a retake of the quiz, with access to past vocab or quiz results. 
"""

import json
import sqlite3
from tkinter import *
from tkinter import messagebox
from google import genai
from google.genai import types

# =====================================================================
# DATABASE & GEMINI FUNCTIONS
# =====================================================================

def init_database():
    """Sets up the SQLite database and table if they do not exist."""
    conn = sqlite3.connect("vocabulary_quest.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            language TEXT,
            topic TEXT,
            vocabulary TEXT,
            score INTEGER,
            total INTEGER
        )
    """)
    conn.commit()
    conn.close()

def generate_words(client, language, topic):
    """Asks Gemini to generate 10 vocabulary words based on the user's chosen language and topic."""
    prompt = (
        f"Generate 10 beginner vocabulary words in {language} about '{topic}'. "
        "For each word, provide the translation, a sentence using the word, and the English translation of that sentence. "
        "Keep sentences simple and beginner-friendly. "
        "Return ONLY a valid JSON list of 10 dictionaries. Each dictionary must have "
        "these exact keys: 'word', 'translation', 'sentence', 'sentence_translation'."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )
    vocab_list = json.loads(response.text)
    return vocab_list

def generate_quiz(client, language, vocab_list):
    """Asks Gemini to create a 5 multiple choice question quiz based on the 10 vocabulary words."""
    prompt = (
        f"Based on this {language} vocabulary list: {vocab_list}, "
        "create a 5-question multiple-choice quiz. "
        "Include questions that ask for the translation, complete a sentence, or match a meaning. "
        "Return ONLY a valid JSON list of 5 dictionaries. Each dictionary must have "
        "these exact keys: 'question', 'options' (a list of 4 choices), and 'answer' "
        "(which must match one of the strings in 'options' exactly)."
    )
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )
    quiz_list = json.loads(response.text)
    return quiz_list

def save_to_database(language, topic, vocab_list, score, total):
    """Scores the user's quiz performance and saves the language, topic, vocabulary words, and quiz score into SQLite."""
    conn = sqlite3.connect("vocabulary_quest.db")
    cursor = conn.cursor()
    vocab_text = json.dumps(vocab_list)
    cursor.execute(
        "INSERT INTO results (language, topic, vocabulary, score, total) VALUES (?, ?, ?, ?, ?)",
        (language, topic, vocab_text, score, total)
    )
    conn.commit()
    conn.close()

def load_from_database():
    """Retrieves all past saved vocabulary sessions and quiz scores from the SQLite database."""
    conn = sqlite3.connect("vocabulary_quest.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, language, topic, vocabulary, score, total FROM results")
    rows = cursor.fetchall()
    conn.close()
    return rows

# =====================================================================
# TKINTER GUI CLASS (Adapted from Canvas Starter Code)
# =====================================================================

class Window():
    """Builds the desktop application window and the buttons for the application."""

    def __init__(self):
        """Creates the labels, text boxes, buttons, and quiz options for the application."""
        init_database()
        self.client = genai.Client()

        self.vocab_list = []
        self.quiz_list = []
        self.user_answers = []
        self.question_index = 0

        self.window = Tk()
        self.window.title("Julia's Vocabulary Quest")

        self.my_label = Label(self.window, text="Choose a language: ")
        self.my_label.grid(row=1, column=0, sticky=W)
        self.text_entry = Entry(self.window, width=20)
        self.text_entry.grid(row=2, column=0, sticky=W)

        self.topic_label = Label(self.window, text="Choose a topic: ")
        self.topic_label.grid(row=1, column=1, sticky=W)
        self.topic_entry = Entry(self.window, width=20)
        self.topic_entry.grid(row=2, column=1, sticky=W)

        Button(self.window, text="Learn Words", width=15, command=self.get_words).grid(row=3, column=0, sticky=W, pady=5)
        Button(self.window, text="Take Quiz", width=15, command=self.start_quiz).grid(row=3, column=1, sticky=W, pady=5)
        Button(self.window, text="Review Saved", width=15, command=self.review_saved).grid(row=3, column=2, sticky=W, pady=5)

        self.output = Text(self.window, width=75, height=16, wrap=WORD)
        self.output.grid(row=5, column=0, columnspan=3, sticky=W, pady=5)

        self.quiz_label = Label(self.window, text="Quiz will appear here after you click 'Take Quiz'.", wraplength=600, justify=LEFT)
        self.quiz_label.grid(row=6, column=0, columnspan=3, sticky=W, pady=5)

        self.selected_choice = StringVar()
        self.radio_buttons = []
        for i in range(4):
            rb = Radiobutton(self.window, text="", variable=self.selected_choice, value="")
            rb.grid(row=7 + i, column=0, columnspan=3, sticky=W)
            self.radio_buttons.append(rb)

        self.submit_button = Button(self.window, text="SUBMIT", width=10, command=self.handle_click)
        self.submit_button.grid(row=11, column=0, sticky=W, pady=5)

        self.window.mainloop()

    def get_words(self):
        """Retrieves 10 vocabulary words from Gemini based on the user's chosen language and topic, then displays them."""
        language = self.text_entry.get().strip()
        topic = self.topic_entry.get().strip()

        if language == "" or topic == "":
            messagebox.showwarning("Missing Info", "Please enter both a language and a topic.")
            return

        self.output.delete("1.0", END)
        self.output.insert(END, "Generating 10 words... Please wait.\n")
        self.window.update()

        self.vocab_list = generate_words(self.client, language, topic)

        self.output.delete("1.0", END)
        number = 1
        for item in self.vocab_list:
            self.output.insert(END, f"{number}. {item['word']} - {item['translation']}\n")
            self.output.insert(END, f"   Sentence: {item['sentence']}\n")
            self.output.insert(END, f"   English: {item['sentence_translation']}\n\n")
            number = number + 1

    def start_quiz(self):
        """Generates a 5 multiple choice question quiz from the vocabulary list."""
        if len(self.vocab_list) == 0:
            messagebox.showwarning("No Words", "Please click 'Learn Words' first.")
            return

        language = self.text_entry.get().strip()
        self.quiz_label.config(text="Creating quiz... Please wait.")
        self.window.update()

        self.quiz_list = generate_quiz(self.client, language, self.vocab_list)
        self.question_index = 0
        self.user_answers = []
        self.show_question()

    def show_question(self):
        """Displays the current quiz question and its 4 choices."""
        current_q = self.quiz_list[self.question_index]
        self.quiz_label.config(text=f"Question {self.question_index + 1}: {current_q['question']}")
        self.selected_choice.set("")

        for i in range(4):
            choice_text = current_q["options"][i]
            self.radio_buttons[i].config(text=choice_text, value=choice_text)

    def handle_click(self):
        """Saves the user's answer when SUBMIT is clicked and moves to the next question."""
        if len(self.quiz_list) == 0:
            return

        answer = self.selected_choice.get()
        if answer == "":
            messagebox.showwarning("No Answer", "Please select an option first.")
            return

        self.user_answers.append(answer)
        self.question_index = self.question_index + 1

        if self.question_index < len(self.quiz_list):
            self.show_question()
        else:
            self.finish_quiz()

    def finish_quiz(self):
        """Grades the user's quiz answers, shows the correct answers, and saves the resultsto SQLite."""
        score = 0
        total = len(self.quiz_list)

        self.output.delete("1.0", END)
        self.output.insert(END, "=== QUIZ RESULTS ===\n\n")

        for i in range(total):
            question_data = self.quiz_list[i]
            user_ans = self.user_answers[i]
            correct_ans = question_data["answer"]

            if user_ans == correct_ans:
                score = score + 1
                status = "Correct"
            else:
                status = "Incorrect"

            self.output.insert(END, f"Q{i + 1}: {question_data['question']}\n")
            self.output.insert(END, f"   Your answer: {user_ans} ({status})\n")
            self.output.insert(END, f"   Correct answer: {correct_ans}\n\n")

        self.output.insert(END, f"Final Score: {score} out of {total}\n")
        self.quiz_label.config(text=f"Quiz finished! Score: {score}/{total} (Saved to database)")
        if score == total:
            self.output.insert(END, "Fantastic! You got a perfect score!\n")
        elif score >= total / 2:
            self.output.insert(END, "Great job! You passed the quiz.\n")
        else:
            self.output.insert(END, "Keep practicing and try again! You'll do better next time.\n")

        language = self.text_entry.get().strip()
        topic = self.topic_entry.get().strip()
        save_to_database(language, topic, self.vocab_list, score, total)

    def review_saved(self):
        """Shows all past vocabulary lists and quiz scores from SQLite in the output box."""
        rows = load_from_database()
        self.output.delete("1.0", END)

        if len(rows) == 0:
            self.output.insert(END, "No saved results yet.")
            return

        self.output.insert(END, "=== SAVED RESULTS ===\n\n")
        for row in rows:
            session_id, lang, topic, vocab_text, score, total = row
            vocab_list = json.loads(vocab_text)

            words_only =[]
            for item in vocab_list:
                words_only.append(item['word'])

            self.output.insert(END, f"Session {session_id}: {lang} ({topic}) - Score: {score}/{total}\n")
            self.output.insert(END, f"words: {', '.join(words_only)}\n\n")
            
if __name__ == "__main__":
    main_window = Window()