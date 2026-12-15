# ESG 披露合规审计

对可持续发展报告按披露要求检索证据页，并生成带页码的结论。证据不足时拒答。

## 项目背景

ESG 是 Environmental, Social and Governance，即环境、社会和治理。可持续发展报告要按一条条披露要求说明公司做了什么。审计时，结论必须能指回报告里的页码和原句。报告通常有几十到上百页，人工逐条翻页慢，直接让模型作答又容易写出报告里没有的句子。

这个系统把这两件事拆开。离线把 PDF 加载、分块、嵌入并写入 Milvus。在线有两条路径：检索页加生成页，一次处理一条披露要求；清单页上传 CSV，对每一行走同一套固定步骤。查询只用披露要求本身。评测若把标注原文一起拼进查询，检索会偏向已经标好的段落，页码命中率会被抬高。

模型只根据检索到的片段写结论、证据原句和页码。片段为空、模型认为证据不够、输出解析不了，或者证据原句不在任何检索片段里，结论都是「证据不足，无法判断」，引用清空。清单的步骤写在代码里：检索、判断有没有片段、写结论，解析失败时最多再写一次。模型不选择下一步，这样每条要求的调用次数和成本可以事先算出来。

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
