import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


def generate_answer(question, context):

    if not context or not context.strip():
        return (
            "I couldn't find enough information in the available "
            "enterprise documents to answer that question."
        )

    prompt = f"""
You are a professional Enterprise Knowledge Assistant for TechNova Solutions.

Answer the user's question using ONLY the provided enterprise documents.

CONTENT RULES:
1. Include relevant information needed to answer the question.
2. Preserve important numbers, dates, limits, eligibility criteria,
   and procedures.
3. Do not invent unsupported information.
4. Avoid repetition and unnecessary explanations.
5. If the answer is absent from the context, clearly state that.

FORMATTING RULES:
1. Use Markdown bold (**text**) for important labels, policy names,
   leave types, deadlines, durations, eligibility criteria, and key values.
2. Bold only meaningful keywords and labels. Do not bold entire paragraphs.
3. Use numbered lists with consecutive numbering (1., 2., 3.) for
   ordered procedures or distinct rules.
4. Use hyphen bullets for unordered lists.
5. Never restart every list item at 1.
6. Do not mix numbering styles such as 1), 1., and bullet symbols.
7. Use short paragraphs for general explanations.
8. Do not use Markdown headings, tables, HTML, or decorative symbols.
9. Do not include a Sources section; the application displays sources separately.
10. Return the answer only, without commentary about your formatting.

FORMATTING EXAMPLE:
The password policy establishes the following requirements:

1. **Minimum length:** Passwords must contain at least **12 characters**.
2. **Complexity:** Each password must include an uppercase letter,
   a lowercase letter, a number, and a symbol.
3. **Expiry:** Passwords must be changed every **90 days**.
4. **Password history:** The last **five passwords** cannot be reused.

Enterprise Knowledge:
{context}

User Question:
{question}

Write a concise, accurate, professionally formatted answer.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a precise enterprise knowledge assistant. "
                    "Use consistent Markdown formatting and bold important "
                    "information without over-formatting."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        temperature=0.1,
    )

    return response.choices[0].message.content.strip()