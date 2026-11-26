from dotenv import load_dotenv

load_dotenv()

from openai import OpenAI, APIError

client = OpenAI()
MODEL_NAME = "gpt-6-luna"

# USD per 1M tokens. for gpt-6-luna.
PRICING = {MODEL_NAME: {"input": 0.1, "output": 0.5}}

QUESTION = "What is recursion?"

LONG_SYSTEM = (
    "You are a senior computer science tutor."
    "You explain concepts step by step, use examples from everyday life,finish with a short python example."
)


SCENARIOS = {
    "1. user only": [
        {"role": "user", "content": QUESTION},
    ],
    "2. short system": [
        {"role": "system", "content": "Answer in one sentence."},
        {"role": "user", "content": QUESTION},
    ],
    "3. long system": [
        {"role": "system", "content": LONG_SYSTEM},
        {"role": "user", "content": QUESTION},
    ],
    "4. developer role": [
        {"role": "developer", "content": "Answer in two sentences."},
        {"role": "user", "content": QUESTION},
    ],
    "5. few-shot (assistant example)": [
        {"role": "system", "content": "Answer in one short sentence."},
        {"role": "user", "content": "What is a variable?"},
        {"role": "assistant", "content": "A named container that stores a value."},
        {"role": "user", "content": QUESTION},
    ],
    "6. multi-turn history": [
        {"role": "system", "content": "You are a concise tutor."},
        {"role": "user", "content": "What is a function?"},
        {"role": "assistant", "content": "A reusable block of code that performs a task."},
        {"role": "user", "content": "What is a loop?"},
        {"role": "assistant", "content": "Code that repeats until a condition is met."},
        {"role": "user", "content": QUESTION},
    ],
}


def run(name, messages, model=MODEL_NAME):
    try:
        resp = client.chat.completions.create(model=model, messages=messages)
    except APIError as e:
        print(f"{name}: API error -> {e}")
        return None

    u = resp.usage
    p = PRICING[model]
    cost = (u.prompt_tokens * p["input"] + u.completion_tokens * p["output"]) / 1_000_000
    return {
        "scenario": name,
        "messages_sent": len(messages),
        "prompt_tokens": u.prompt_tokens,
        "completion_tokens": u.completion_tokens,
        "total_tokens": u.total_tokens,
        "cost_usd": cost,
        "answer": resp.choices[0].message.content,
    }


def main():
    results = []
    for name, messages in SCENARIOS.items():
        r = run(name, messages)
        if r:
            results.append(r)


    if not results:
        raise SystemExit("No successful calls. Check your key, model name and credits.")


    # Summary table
    print(f"\n{'Scenario':<34}{'Msgs':>5}{'In':>7}{'Out':>7}{'Total':>7}{'Cost (USD)':>14}")
    print("-" * 74)
    for r in results:
        print(
            f"{r['scenario']:<34}{r['messages_sent']:>5}{r['prompt_tokens']:>7}"
            f"{r['completion_tokens']:>7}{r['total_tokens']:>7}{r['cost_usd']:>14.8f}"
        )
    print("-" * 74)
    print(
        f"{'TOTAL':<34}{'':>5}{sum(r['prompt_tokens'] for r in results):>7}"
        f"{sum(r['completion_tokens'] for r in results):>7}"
        f"{sum(r['total_tokens'] for r in results):>7}"
        f"{sum(r['cost_usd'] for r in results):>14.8f}"
    )

    print("\n" + "=" * 74)
    print("ANSWERS")
    for r in results:
        print(f"\n--- {r['scenario']} ---")
        print(r["answer"])
    
    # Quick comparison against the baseline
    base = results[0]
    print("\nPrompt-token change vs. baseline (user only):")
    for r in results[1:]:
        diff = r["prompt_tokens"] - base["prompt_tokens"]
        print(f"  {r['scenario']:<34}{diff:+d} tokens")


if __name__ == "__main__":
    main()
######################################################################################
#                              Resulted Cost Analysis                                #
######################################################################################
# Scenario                           Msgs     In    Out  Total    Cost (USD)          #
# --------------------------------------------------------------------------          #
# 1. user only                          1     10    191    201    0.00009650          #
# 2. short system                       2     19     50     69    0.00002690          #
# 3. long system                        2     41    235    276    0.00012160          #
# 4. developer role                     2     19     70     89    0.00003690          #
# 5. few-shot (assistant example)       4     43     38     81    0.00002330          #
# 6. multi-turn history                 6     69     51    120    0.00003240          #
# --------------------------------------------------------------------------          #
# TOTAL                                      201    635    836    0.00033760          #
                                                                                      #
# Prompt-token change vs. baseline (user only):                                       #
#   2. short system                   +9 tokens                                       #
#   3. long system                    +31 tokens                                      #
#   4. developer role                 +9 tokens                                       #
#   5. few-shot (assistant example)   +33 tokens                                      #
#   6. multi-turn history             +59 tokens                                      #
#######################################################################################
#######################################################################################
#                                       ANSWERS                                       #
#######################################################################################
#                                   --- 1. user only ---
# **Recursion** is when a process solves a problem by calling on a smaller version of itself.

# In programming, a recursive function calls itself until it reaches a **base case**—a condition that stops the calls. For example, to count down:

# ```python
# def count_down(n):
#     if n == 0:          # base case
#         print("Done!")
#     else:
#         print(n)
#         count_down(n - 1)  # smaller version of the problem
# ```

# Without a base case, recursion can continue indefinitely.

#                                   --- 2. short system ---
# Recursion is a technique where a function or process solves a problem by calling itself on smaller parts, stopping when it reaches a base case.

#                                   --- 3. long system ---
# **Recursion** is when a function solves a problem by calling itself on a smaller version of that problem.

# Think of opening nested boxes: each box contains a smaller box, until you reach the final empty one. That empty box is like a **base case**—the condition that stops the recursion.

# A recursive function usually has two parts:

# 1. **Base case:** Stop when the problem is small enough.
# 2. **Recursive case:** Call the function again with a smaller problem.

# For example, counting down gets closer to zero with every call. Once it reaches zero, the function stops:

# ```python
# def countdown(n):
#     if n == 0:  # Base case
#         print("Done!")
#         return

#     print(n)
#     countdown(n - 1)  # Recursive case

# countdown(3)
# ```

#                                   --- 4. developer role ---
# Recursion is a way of solving a problem by having a function or process call itself on smaller or simpler versions of the problem. It needs a stopping condition, called a base case, to prevent it from continuing forever.

#                                   --- 5. few-shot (assistant example) ---
# Recursion is when a function or process calls itself to solve a problem in smaller steps.

#                                   --- 6. multi-turn history ---
# Recursion is when a function calls itself, usually on a smaller problem, until it reaches a stopping condition.