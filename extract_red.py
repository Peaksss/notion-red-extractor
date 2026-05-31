import requests
import os

NOTION_TOKEN = os.environ["NOTION_TOKEN"]
DATABASE_ID = os.environ["DATABASE_ID"]

HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",
    "Content-Type": "application/json",
}

def get_all_pages():
    url = f"https://api.notion.com/v1/databases/{DATABASE_ID}/query"
    response = requests.post(url, headers=HEADERS)
    data = response.json()
    return data.get("results", [])

def get_red_text_from_page(page_id):
    url = f"https://api.notion.com/v1/blocks/{page_id}/children?page_size=100"
    response = requests.get(url, headers=HEADERS)
    blocks = response.json().get("results", [])
    
    red_sentences = []
    
    for block in blocks:
        block_type = block.get("type")
        content = block.get(block_type, {})
        rich_text = content.get("rich_text", [])
        
        for text_obj in rich_text:
            annotations = text_obj.get("annotations", {})
            color = annotations.get("color", "default")
            if "red" in color:
                text = text_obj.get("plain_text", "").strip()
                if text:
                    red_sentences.append(text)
    
    return "\n".join(red_sentences)

def update_page_highlight(page_id, red_text, properties):
    """找到正确的文本属性名并写入"""
    # 找出数据库里类型为 rich_text 的属性
    text_props = [k for k, v in properties.items() if v.get("type") == "rich_text"]
    print(f"  可用的文本属性: {text_props}")
    
    if not text_props:
        print("  ❌ 没有找到文本类型属性")
        return 0
    
    # 优先用"重点"，否则用第一个
    prop_name = "重点" if "重点" in text_props else text_props[0]
    print(f"  使用属性: {prop_name}")
    
    url = f"https://api.notion.com/v1/pages/{page_id}"
    payload = {
        "properties": {
            prop_name: {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {"content": red_text[:2000]}
                    }
                ]
            }
        }
    }
    response = requests.patch(url, headers=HEADERS, json=payload)
    if response.status_code != 200:
        print(f"  错误详情: {response.json()}")
    return response.status_code

def main():
    print("开始提取红色重点...")
    pages = get_all_pages()
    print(f"共找到 {len(pages)} 个页面")
    
    for page in pages:
        page_id = page["id"]
        properties = page.get("properties", {})
        
        title_prop = properties.get("日期", {})
        title_list = title_prop.get("title", [])
        title = title_list[0]["plain_text"] if title_list else "未知标题"
        
        print(f"处理页面: {title}")
        red_text = get_red_text_from_page(page_id)
        
        if red_text:
            status = update_page_highlight(page_id, red_text, properties)
            print(f"  ✅ 找到红色内容，已写入（状态码: {status}）")
        else:
            print(f"  ⏭️  没有红色内容，跳过")
    
    print("全部完成！")

if __name__ == "__main__":
    main()
