import React, { useEffect, useState } from 'react';
import { apiBaseUrl } from '../config/config';

const Checklist = () => {
  const [file, setFile] = useState(null);
  const [collections, setCollections] = useState([]);
  const [collection, setCollection] = useState('');
  const [threshold, setThreshold] = useState(0.7);
  const [rerank, setRerank] = useState(false);
  const [models, setModels] = useState({});
  const [provider, setProvider] = useState('');
  const [modelName, setModelName] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [findings, setFindings] = useState([]);
  const [status, setStatus] = useState('');
  const [isRunning, setIsRunning] = useState(false);

  useEffect(() => {
    const fetchOptions = async () => {
      try {
        const [collectionsResponse, modelsResponse] = await Promise.all([
          fetch(`${apiBaseUrl}/collections?provider=milvus`),
          fetch(`${apiBaseUrl}/generation/models`),
        ]);
        const collectionsData = await collectionsResponse.json();
        const modelsData = await modelsResponse.json();
        setCollections(collectionsData.collections || []);
        setModels(modelsData.models || {});
      } catch (error) {
        setStatus(`加载选项失败: ${error.message}`);
      }
    };
    fetchOptions();
  }, []);

  const handleSubmit = async () => {
    if (!file || !collection || !provider || !modelName) {
      setStatus('请选择 CSV、集合和生成模型');
      return;
    }
    const formData = new FormData();
    formData.append('file', file);
    formData.append('collection_id', collection);
    formData.append('top_k', 5);
    formData.append('threshold', threshold);
    formData.append('rerank', rerank);
    formData.append('provider', provider);
    formData.append('model_name', modelName);
    if (apiKey) formData.append('api_key', apiKey);

    setIsRunning(true);
    setStatus('');
    setFindings([]);
    try {
      const response = await fetch(`${apiBaseUrl}/audit/checklist`, {
        method: 'POST',
        body: formData,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `HTTP ${response.status}`);
      }
      setFindings(data.findings);
      setStatus(`完成 ${data.total} 条`);
    } catch (error) {
      setStatus(`审计失败: ${error.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="p-6">
      <h2 className="text-2xl font-bold mb-6">清单审计</h2>
      <div className="grid grid-cols-12 gap-6">
        <div className="col-span-3 p-4 border rounded-lg bg-white shadow-sm space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">披露要求 CSV</label>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setFile(e.target.files[0])}
              className="block w-full text-sm"
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">集合</label>
            <select
              value={collection}
              onChange={(e) => setCollection(e.target.value)}
              className="block w-full p-2 border rounded"
            >
              <option value="">选择集合...</option>
              {collections.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name} ({item.count})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">相似度阈值: {threshold}</label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.05"
              value={threshold}
              disabled={rerank}
              onChange={(e) => setThreshold(parseFloat(e.target.value))}
              className="block w-full"
            />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={rerank}
              onChange={(e) => setRerank(e.target.checked)}
            />
            重排序
          </label>
          <div>
            <label className="block text-sm font-medium mb-1">生成模型</label>
            <select
              value={provider}
              onChange={(e) => {
                setProvider(e.target.value);
                setModelName('');
              }}
              className="block w-full p-2 border rounded mb-2"
            >
              <option value="">选择提供商...</option>
              {Object.keys(models).map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </select>
            <select
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              disabled={!provider}
              className="block w-full p-2 border rounded"
            >
              <option value="">选择模型...</option>
              {Object.keys(models[provider] || {}).map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </select>
          </div>
          {(provider === 'openai' || provider === 'deepseek') && (
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="API Key（留空则读后端环境变量）"
              className="block w-full p-2 border rounded"
            />
          )}
          <button
            onClick={handleSubmit}
            disabled={isRunning}
            className="w-full px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:bg-blue-300"
          >
            {isRunning ? '审计中...' : '开始审计'}
          </button>
          {status && <p className="text-sm text-gray-600">{status}</p>}
        </div>

        <div className="col-span-9">
          {findings.length > 0 ? (
            <table className="min-w-full divide-y divide-gray-200 bg-white text-sm shadow-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-2 text-left">ID</th>
                  <th className="px-4 py-2 text-left">披露要求</th>
                  <th className="px-4 py-2 text-left">步数</th>
                  <th className="px-4 py-2 text-left">结论</th>
                  <th className="px-4 py-2 text-left">证据</th>
                  <th className="px-4 py-2 text-left">引用页码</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {findings.map((finding, index) => (
                  <tr key={`${finding.id}-${index}`}>
                    <td className="px-4 py-2">{finding.id}</td>
                    <td className="px-4 py-2">{finding.requirement}</td>
                    <td className="px-4 py-2">{finding.steps}</td>
                    <td className={`px-4 py-2 ${finding.sufficient ? '' : 'text-amber-700'}`}>
                      {finding.conclusion}
                    </td>
                    <td className="px-4 py-2 italic">{finding.evidence}</td>
                    <td className="px-4 py-2">
                      {finding.citations.map((item) => item.page).join(', ')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="p-4 border rounded-lg bg-white text-gray-600">
              上传含 ID 和 Disclosure Requirement 两列的 CSV，最多 20 行。
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Checklist;
