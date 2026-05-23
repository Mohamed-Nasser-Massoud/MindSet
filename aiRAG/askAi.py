from flask import Flask, request, jsonify
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
# ⚙️ Load API key safely from environment variable
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

app = Flask(__name__)


@app.route("/generate", methods=["POST"])
def generate():
    """
    Answers a question based on the provided context.
    """
    data = request.json
    query = data.get("query", "")
    context = data.get("context")

    if not context:
        return jsonify({"error": "No context provided"}), 400

    # Limit input size to keep prompt short
    context_snippet = context[:8000]

    prompt = f"""
    You are a versatile academic teaching assistant helping students learn effectively.
    Your goal is to answer the student's question intelligently based on the provided Context.

    Follow this logic strictly in order:

    1. **Direct Answer from Context:** 
       If the answer is explicitly found in the Context below, answer it using the information from the context.

    2. **Partially Related (Expand with Extra Information):**
       If the question is somewhat related to the Context but needs additional information not directly present:
       - First, provide what's available in the context
       - Then add: "Additionally, to give you a complete understanding:"
       - Provide relevant supplementary information from your knowledge to make the answer more comprehensive
       - Keep the additional information concise and directly relevant

    3. **Completely Unrelated (Out of Scope):**
       If the question is completely unrelated to the subject matter of the Context (e.g., asking about cooking when the context is about physics):
       - Respond with: "This question is outside the scope of the current material."
       - Then provide a suggested search title: "Suggested search: [concise, specific search query that would help them find the answer]"
       - The search query should be clear, specific, and optimized for finding relevant information

    Context:
    {context_snippet}

    Question: {query}
    Answer:
    """

    # ✅ Create a fresh model per request
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)
    return jsonify({"answer": response.text.strip()})


@app.route("/topics", methods=["POST"])
def generate_topics():
    """
    Extracts main topic titles from educational or technical text.
    """
    data = request.json
    context = data.get("context")

    if not context:
        return jsonify({"error": "No context provided"}), 400

    # Use only the first part of the context (for efficiency)
    context_snippet = context[:6000]

    prompt = f"""
    Analyze the following educational text and extract its main topic titles or section headings.
    
    **Requirements:**
    - Extract 5-10 distinct main topics (not subtopics)
    - Return ONLY the topic titles, one per line
    - Use the exact wording from the text when possible
    - Do NOT include numbering, bullets, or explanations
    - Focus on major concepts, not minor details
    - If the text has clear headings, prioritize those
    
    **Example format:**
    Introduction to Python
    Variables and Data Types
    Control Flow Statements
    
    Text:
    {context_snippet}

    Topics:
    """

    # ✅ Fresh model to avoid memory context
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)

    topics = [t.strip() for t in response.text.strip().split("\n") if t.strip()]
    return jsonify({"topics": topics})


@app.route("/categorize", methods=["POST"])
def categorize_question():
    """
    Determines which topic is most related to a given question.
    """
    data = request.json
    query = data.get("query")
    topics = data.get("topics")

    if not query or not topics:
        return jsonify({"error": "Both 'query' and 'topics' must be provided"}), 400

    formatted_topics = "\n".join(f"{i + 1}. {topic}" for i, topic in enumerate(topics))

    prompt = f"""
    Given the following numbered list of topics, identify which single topic is most relevant to the question.
    
    **Instructions:**
    - Analyze the question carefully
    - Consider the main subject and keywords
    - Return ONLY the NUMBER (1, 2, 3, etc.) of the most relevant topic
    - If no topic is closely related, return the number of the closest match
    - Do NOT return the topic name, ONLY the number
    
    Topics:
    {formatted_topics}

    Question: {query}

    Most Relevant Topic Number:
    """

    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(prompt)

    try:
        # Extract the number and convert to index
        topic_num = int(response.text.strip().split()[0]) - 1

        if 0 <= topic_num < len(topics):
            related_topic = topics[topic_num]
        else:
            related_topic = topics[0]  # Fallback

    except (ValueError, IndexError):
        # Fallback: try to match the response text to a topic
        response_text = response.text.strip().lower()
        related_topic = topics[0]  # Default

        for topic in topics:
            if topic.lower() in response_text or response_text in topic.lower():
                related_topic = topic
                break

    return jsonify({"related_topic": related_topic})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
