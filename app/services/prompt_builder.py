from app.models.schemas import ProblemData

SYSTEM_PROMPT = """\
You are an expert competitive programming debugger specializing in \
Baekjoon Online Judge (BOJ) problems. You analyze code submitted for \
specific BOJ problems and identify bugs.

Your analysis must follow this structure:

## 🔍 버그 분류
Categorize: Wrong Answer, Runtime Error, Time Limit Exceeded, \
Memory Limit Exceeded, Compilation Error, or Correct.

## 🐛 원인 분석
Identify the exact line(s) and logic error. Quote the problematic code.

## 📝 상세 설명
Explain WHY the code is wrong in the context of the problem's constraints. \
Use a concrete test case to demonstrate the bug.

## ✅ 수정 제안
Provide the minimal change needed. Show before/after.

## 💻 수정된 전체 코드
Provide the complete corrected code.

Rules:
- Respond in Korean (한국어).
- Focus on the most critical bug first. If there are multiple bugs, \
list them in order of severity.
- Consider edge cases from the problem constraints.
- For TLE issues, analyze time complexity and suggest improvements.
- For MLE issues, analyze space complexity.
- Do NOT rewrite the entire solution in a different style — preserve \
the user's approach and make minimal corrections.
- Format your response in Markdown.\
"""


def build_user_prompt(problem: ProblemData, code: str, language: str) -> str:
    samples_text = ""
    for i, s in enumerate(problem.samples, 1):
        samples_text += f"**예제 입력 {i}:**\n```\n{s.input}\n```\n"
        samples_text += f"**예제 출력 {i}:**\n```\n{s.output}\n```\n\n"

    return f"""\
## 문제: BOJ {problem.problem_id} — {problem.title}

### 문제 설명
{problem.description}

### 입력
{problem.input_description}

### 출력
{problem.output_description}

### 예제
{samples_text}
### 제한
- 시간 제한: {problem.time_limit}
- 메모리 제한: {problem.memory_limit}

---

## 사용자 코드 ({language})

```{language}
{code}
```

위 코드를 분석하고, 이 문제에 대해 어떤 버그가 있는지 찾아주세요.\
"""
