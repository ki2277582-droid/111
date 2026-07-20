/* rag.js - 素材库 RAG：浏览器内本地 embedding（transformers.js）
 * 通过 <script type="module" src="rag.js"> 加载，暴露 window.RAG。
 * 首次使用需联网下载模型（约 25–95MB，视量化版本），之后浏览器缓存、离线可用。
 * 模型默认走 huggingface.co（需梯子，可在设置页改 hf-mirror.com）；库与 wasm 已本地化（项目根目录），不走 CDN。
 */
// 库已本地化：项目根目录下 transformers.web.js + ort-wasm-simd-threaded.jsep.{mjs,wasm}
// （取自 @huggingface/transformers@3.4.0 的 dist/）。彻底不走 CDN，规避国内 CDN 被墙。
const MODEL = 'Xenova/bge-small-zh-v1.5';   // 中文优化，512 维
// 模型仓库有 model_quantized.onnx / model_uint8.onnx / model.onnx，无 model_q8.onnx。
// 优先小量化版，失败逐级回退到 fp32（model.onnx 一定存在）。
const DTYPE_CHAIN = ['q8', 'uint8', 'fp32'];

let _tf = null, _pipe = null;
let _mirror = 'https://huggingface.co';
let _status = 'idle', _statusMsg = '';

function setStatus(s, msg){
  _status = s; _statusMsg = msg || '';
  try { window.dispatchEvent(new CustomEvent('rag-status', {detail:{status:s, msg:_statusMsg}})); } catch(e){}
}

async function loadLib(){
  setStatus('loading-lib', '加载向量库（本地）…');
  try{
    const tf = await import('./transformers.web.js');
    // wasm 也从本地加载（与库同目录），避免默认回 jsdelivr 被墙
    try{ tf.env.backends.onnx.wasm.wasmPaths = new URL('.', import.meta.url).href; }catch(e){}
    console.info('[RAG] 向量库加载自本地 ./transformers.web.js');
    return tf;
  }catch(e){
    throw new Error('本地 transformers.web.js 加载失败：' + (e && e.message ? e.message : String(e))
      + '。请确认根目录有 transformers.web.js 与 ort-wasm-simd-threaded.jsep.{mjs,wasm}。');
  }
}

async function ensureModel(){
  if(_pipe) return _pipe;
  try{
    if(!_tf){
      _tf = await loadLib();
      _tf.env.allowLocalModels = false;
      _tf.env.remoteHost = _mirror;
    }
    let lastErr = null;
    for(const dt of DTYPE_CHAIN){
      try{
        setStatus('loading-model', `下载/加载向量模型（${dt}，首次较慢）…`);
        _pipe = await _tf.pipeline('feature-extraction', MODEL, { dtype: dt });
        setStatus('ready', '向量模型就绪');
        console.info('[RAG] 模型就绪，dtype=' + dt);
        return _pipe;
      }catch(e){
        lastErr = e; _pipe = null;
        console.warn('[RAG] dtype=' + dt + ' 加载失败，换下一个:', e && e.message);
      }
    }
    throw lastErr || new Error('所有 dtype 均失败');
  }catch(e){
    setStatus('error', '向量模型加载失败：' + (e && e.message ? e.message : String(e)));
    console.error('[RAG] model load failed:', e);
    throw e;
  }
}

const RAG = {
  get status(){ return _status; },
  get statusMsg(){ return _statusMsg; },
  configure(opts){
    if(opts && opts.mirror){
      _mirror = String(opts.mirror).replace(/\/+$/, '');
      if(_tf) _tf.env.remoteHost = _mirror;
    }
  },
  /** 文本切块：段落感知 + ~500 字 + 64 字重叠，跳过空块（近似 512/64 token） */
  chunkText(text, size=500, overlap=64){
    if(!text) return [];
    const paras = String(text).split(/\n\s*\n/).map(s=>s.trim()).filter(Boolean);
    const chunks = [];
    let buf = '';
    for(const p of paras){
      const cand = buf ? buf + '\n' + p : p;
      if(cand.length > size && buf){
        chunks.push(buf.trim());
        buf = buf.slice(-overlap) + '\n' + p;   // 带上尾部重叠
      } else {
        buf = cand;
      }
      while(buf.length > size){                  // 单段超长硬切
        chunks.push(buf.slice(0, size).trim());
        buf = buf.slice(size - overlap);
      }
    }
    if(buf.trim()) chunks.push(buf.trim());
    return chunks.filter(c => c.length > 0);
  },
  /** 批量嵌入，返回归一化向量 number[][] */
  async embed(texts){
    if(!texts || !texts.length) return [];
    const pipe = await ensureModel();
    const out = await pipe(texts, { pooling:'mean', normalize:true });
    return out.tolist();
  },
  /** 归一化向量的余弦相似度（= 点积） */
  cosine(a, b){
    let s = 0;
    const n = Math.min(a.length, b.length);
    for(let i=0;i<n;i++) s += a[i]*b[i];
    return s;
  },
};

window.RAG = RAG;
