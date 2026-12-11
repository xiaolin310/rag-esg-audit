# ESG 披露合规审计

对可持续发展报告按披露要求检索证据页，并生成带页码的结论。证据不足时拒答。

离线依次完成加载 PDF、分块、嵌入和写入向量库。在线可以手工检索并生成，也可以上传披露要求清单，按行给出结论。

## 环境

- Python 3.12
- Node.js 18 或以上
- [uv](https://docs.astral.sh/uv/)（也可用 pip）

## 安装

在仓库根目录创建虚拟环境并安装依赖。macOS 使用 `requirements_mac.txt`。Linux 使用 `requirements_ubun.txt`。

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
```

然后安装对应依赖：

```bash
# macOS
uv pip install -r requirements_mac.txt

# Linux
uv pip install -r requirements_ubun.txt
```

使用 OpenAI 或 DeepSeek 生成时，设置 `OPENAI_API_KEY` 或 `DEEPSEEK_API_KEY`。

## 启动

后端在 8000 端口，与 `frontend/src/config/config.js` 中的开发地址一致。

```bash
cd backend
uvicorn main:app --reload --port 8000 --host 0.0.0.0
```

另开一个终端启动前端：

```bash
cd frontend
npm install
npm run dev
```

浏览器打开前端地址。先加载 PDF，再分块、嵌入、建索引，然后使用检索、生成、评估或清单审计。仓库不包含现成的向量库。
