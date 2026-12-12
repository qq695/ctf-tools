import os
import json
import requests
import gradio as gr

# ================= 配置区域 =================
API_KEY = os.getenv("ZHIPU_API_KEY", "")
if not API_KEY:
    raise SystemExit("请先设置环境变量 ZHIPU_API_KEY")
BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
MODEL = "glm-4-flash"


# ============================================

def audit_code_web(code_snippet):
    """核心逻辑：调用大模型并返回格式化的 Markdown 报告"""
    if not code_snippet.strip():
        return "⚠️ 请输入需要审计的代码。"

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

    try:
        r = requests.post(f"{BASE_URL}/chat/completions",
                          headers={"Authorization": f"Bearer {API_KEY}"},
                          json={"model": MODEL, "messages": messages, "temperature": 0.1})

        if r.status_code != 200:
            return f"❌ API 请求失败: {r.text}"

        result_text = r.json()["choices"][0]["message"]["content"]

        # 清理 Markdown 格式
        if result_text.startswith("```json"):
            result_text = result_text[7:-3].strip()
        elif result_text.startswith("```"):
            result_text = result_text[3:-3].strip()

        result_json = json.loads(result_text)
        vulns = result_json.get("vulnerabilities", [])

        # 把 JSON 变成好看的 Markdown 报告
        if not vulns:
            return "### ✅ 审计完成\n未发现明显的高危漏洞。"

        report = f"### 🚨 审计完成：发现 {len(vulns)} 个潜在漏洞！\n\n"
        for idx, v in enumerate(vulns, 1):
            report += f"#### [{idx}] 🎯 {v.get('type', '未知漏洞')}\n"
            report += f"- **📍 位置**：`{v.get('line', '未知')}`\n"
            report += f"- **📖 说明**：{v.get('description', '无')}\n"
            report += f"- **💣 利用思路**：`{v.get('payload', '无')}`\n"
            report += "---\n"

        return report

    except Exception as e:
        return f"❌ 解析失败，大模型没有按格式输出。\n错误信息：{e}\n原始返回：{result_text}"


# ================= Gradio 网页界面 =================
# 预设一段有漏洞的测试代码，方便演示
default_code = """<?php
$file = $_GET['file'];
include($file);
?>"""

with gr.Blocks(title="CTF AI 代码审计助手") as demo:
    gr.Markdown("## 🛡️ CTF AI 代码审计助手 (Powered by GLM-4)")
    gr.Markdown("在下方粘贴你的 PHP / Python / Java 源码，AI 将自动分析潜在的漏洞并给出 Payload 提示。")

    with gr.Row():
        with gr.Column():
            code_input = gr.Textbox(
                label="输入待审计的代码",
                lines=12,
                value=default_code,
                placeholder="在这里粘贴代码..."
            )
            audit_btn = gr.Button("🚀 开始审计", variant="primary")

        with gr.Column():
            code_output = gr.Markdown(label="审计报告")

    audit_btn.click(fn=audit_code_web, inputs=code_input, outputs=code_output)

if __name__ == "__main__":
    # 启动网页
    demo.launch(server_name="127.0.0.1", server_port=7862, share=False)