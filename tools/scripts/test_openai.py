from openai import OpenAI
import httpx
import os
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')



# 代理配置（修改为您的实际代理）
PROXY_URL = "http://127.0.0.1:7897"  # Clash/V2Ray常用端口: 7890/1080
# API_KEY = "<your-api-key>"  # 替换为您的实际密钥

# 设置环境变量代理（双重保证）
# os.environ["HTTP_PROXY"] = PROXY_URL
# os.environ["HTTPS_PROXY"] = PROXY_URL


def create_openai_client():
    """创建带有代理的OpenAI客户端"""
    try:
        # 创建自定义HTTP客户端
        http_client = httpx.Client(
            transport=httpx.HTTPTransport(proxy=PROXY_URL),
            timeout=httpx.Timeout(30.0, connect=15.0),
            limits=httpx.Limits(max_connections=5, max_keepalive_connections=2)
        )

        # 创建OpenAI客户端
        client = OpenAI(
            api_key=API_KEY,
            http_client=http_client
        )
        return client
    except Exception as e:
        logging.error(f"创建客户端失败: {str(e)}")
        return None


def test_proxy_connection():
    """测试代理连接是否真正有效"""
    try:
        test_client = httpx.Client(
            transport=httpx.HTTPTransport(proxy=PROXY_URL),
            timeout=5.0
        )
        response = test_client.get("https://api.openai.com/v1/models",
                                   headers={"Authorization": f"Bearer {API_KEY}"})

        print(response)

        if response.status_code == 200:
            logging.info("✅ 代理测试成功，可访问OpenAI API")
            return True
        else:
            logging.error(f"代理测试失败，状态码: {response.status_code}")
            logging.error(f"响应内容: {response.text}")
            return False
    except Exception as e:
        logging.error(f"代理连接异常: {str(e)}")
        return False


def ask_chatgpt(client, prompt, model="gpt-4-turbo"):
    """向ChatGPT发送请求并获取响应"""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=500
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"API调用错误: {str(e)}"


def main():
    # 测试代理连接
    if not test_proxy_connection():
        print("代理设置失败，请检查代理配置")
        return

    # 创建客户端
    client = create_openai_client()
    if not client:
        print("无法创建OpenAI客户端")
        return

    print("✅ 代理设置成功")
    print("开始与ChatGPT对话（输入 'exit' 退出）\n")

    while True:
        try:
            user_input = input("你: ")
            if user_input.lower() in ["exit", "quit", "q"]:
                break

            if not user_input.strip():
                continue

            # 获取响应
            response = ask_chatgpt(client, user_input)

            # 打印响应
            print("\nAI:", response)
            print("-" * 50 + "\n")

        except KeyboardInterrupt:
            print("\n对话已终止")
            break
        except Exception as e:
            print(f"\n发生错误: {str(e)}")


def run_chat(client, model, prompt):
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}]
    )
    print(resp.choices[0].message.content)


def run_response(client: OpenAI, model, prompt):
    resp = client.responses.create(
        model=model,
        input=prompt,
    )
    print(resp.output_text)


if __name__ == "__main__":
    API_KEY = "<your-api-key>"
    # 使用统一的客户端管理器获取客户端
    from factories.client_manager import get_client
    client = get_client(api_key=API_KEY, base_url="https://aiproxy.lmzgc.cn:8080/v1")
    # main()
    model = 'gpt-5.2'
    run_chat(client, model, "你是谁？")
    # run_response(client, model, "你是谁")
