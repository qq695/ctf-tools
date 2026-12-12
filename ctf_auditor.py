import os
import json
import requests

# ================= 配置区域 =================
API_KEY = os.getenv("ZHIPU_API_KEY", "")
if not API_KEY:
    raise SystemExit("请先设置环境变量 ZHIPU_API_KEY")
BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
MODEL = "glm-4-flash"


# ============================================

def audit_code(code_snippet):
    """调用大模型分析代码漏洞"""

    system_prompt = """你是一个资深的 CTF Web 安全专家。你的任务是审计用户提供的代码，找出其中可能存在的漏洞。
你必须严格按照以下 JSON 格式输出，不要输出任何其他多余的解释文字：
{
    "vulnerabilities": [
        {
            "type": "漏洞类型（如 RCE, SQLi, 文件包含, 反序列化等）",
            "line": "所在行号或代码片段",
            "description": "漏洞的简要说明",
            "payload": "给出一个可能的利用 Payload 或思路"
        }
    ]
}
如果代码安全，请输出：{"vulnerabilities": []}"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"请审计以下代码：\n```\n{code_snippet}\n```"}
    ]

    print("\n[🔍 正在召唤 AI 专家进行审计...]")
    r = requests.post(f"{BASE_URL}/chat/completions",
                      headers={"Authorization": f"Bearer {API_KEY}"},
                      json={"model": MODEL, "messages": messages, "temperature": 0.1})

    if r.status_code != 200:
        return f"❌ API 请求失败: {r.text}"

    try:
        result_text = r.json()["choices"][0]["message"]["content"]
        # 清理大模型可能带出的 Markdown 格式 (```json ... ```)
        if result_text.startswith("```json"):
            result_text = result_text[7:-3].strip()
        elif result_text.startswith("```"):
            result_text = result_text[3:-3].strip()

        result_json = json.loads(result_text)
        return result_json
    except Exception as e:
        return f"❌ 解析结果失败，大模型没有按格式输出。原始返回：\n{result_text}"


def print_report(result):
    """把 JSON 结果打印成漂亮的终端报告"""
    if isinstance(result, str):  # 如果返回的是报错信息
        print(result)
        return

    vulns = result.get("vulnerabilities", [])
    if not vulns:
        print("\n✅ 审计完成：未发现明显的高危漏洞。")
        return

    print(f"\n🚨 审计完成：发现 {len(vulns)} 个潜在漏洞！")
    print("=" * 50)
    for idx, v in enumerate(vulns, 1):
        print(f"[{idx}] 🎯 漏洞类型: {v.get('type', '未知')}")
        print(f"    📍 位置: {v.get('line', '未知')}")
        print(f"    📖 说明: {v.get('description', '无')}")
        print(f"    💣 利用思路: {v.get('payload', '无')}")
        print("-" * 50)


def main():
    print("=========================================")
    print(" 🛡️  CTF AI 代码审计助手 (Powered by GLM-4)")
    print("=========================================")
    print("请输入你想审计的代码（输入 'EOF' 结束并开始审计）：\n")

    lines = []
    while True:
        try:
            line = input()
            if line.strip() == "EOF":
                break
            lines.append(line)
        except KeyboardInterrupt:
            break

    code_snippet = "\n".join(lines)
    if not code_snippet.strip():
        print("未输入代码，退出。")
        return

    result = audit_code(code_snippet)
    print_report(result)


if __name__ == "__main__":
    main()