// 前端学科选项。实验步骤 4：新增课程在此登记（第 4 处改动）
export const SUBJECTS = [
  { id: "math", name: "高等数学（无穷级数）" },
  { id: "code", name: "程序设计基础" },
  { id: "linalg", name: "线性代数" },
  { id: "calculus", name: "微积分" },
  { id: "mycourse", name: "数据结构（新增课程）" },   // ← 新增课程
];

const BASE = "http://127.0.0.1:8000";

export async function search(query, mode = "hybrid", top_k = 3) {
  const r = await fetch(`${BASE}/api/search`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, mode, top_k }),
  });
  return r.json();
}

export async function stats() {
  return (await fetch(`${BASE}/api/rag/stats`)).json();
}
