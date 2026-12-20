import { useEffect, useState } from 'react';
import { FlaskConical, LoaderCircle } from 'lucide-react';
import { api } from '../lib/api';
import { number, percent, type EvaluationV3 as Data } from '../lib/types';

const componentNames: Record<string, string> = { aux_labels: 'Nhãn phụ (LOC, ORG…)', architecture: 'Kiến trúc lớn hơn', static_vectors: 'Word vectors tự train', pretrain: 'Tự pretrain tok2vec', schedule: 'Warmup + giảm LR', augmentation: 'Augmentation', beam_training: 'Huấn luyện beam' };
export function EvaluationV3() {
  const [data, setData] = useState<Data | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    api.evaluationV3(controller.signal).then(result => { if (!controller.signal.aborted) setData(result); }).catch(() => { if (!controller.signal.aborted) setFailed(true); });
    return () => controller.abort();
  }, []);
  if (failed) return null;
  if (!data) return <div className="panel loading-panel" role="status"><LoaderCircle className="spin" />Đang tải kết quả v3…</div>;
  if (data.status === 'not_available') return <section className="panel" aria-labelledby="v3-heading"><h2 id="v3-heading">Thí nghiệm v3</h2><p>Chưa có kết quả thí nghiệm v3.</p></section>;
  const maxF1 = Math.max(...data.learning_curve.map(p => p.f1), 0.0001);
  return <section className="panel" aria-labelledby="v3-heading">
    <div className="section-intro"><h2 id="v3-heading"><FlaskConical size={18} /> Thí nghiệm v3</h2>
      <p>{data.status === 'final' ? 'Model và policy đã khóa trên validation, sau đó chấm một lần trên holdout v3 (3.000 document chưa từng dùng).' : 'Đang ở giai đoạn chọn trên validation; holdout v3 chưa được chấm.'}</p></div>
    {data.holdout && <><h3>Holdout v3 ({number(data.holdout.documents)} document)</h3>
      <table className="v3-table"><thead><tr><th>Engine</th><th>Precision</th><th>Recall</th><th>F1</th><th>CI 95% F1</th></tr></thead><tbody>
        {Object.entries(data.holdout.engines).map(([name, s]) => <tr key={name}><td>{name}</td><td>{percent(s.precision)}</td><td>{percent(s.recall)}</td><td><strong>{percent(s.f1)}</strong></td><td className="ci">{s.ci95?.f1 ? `${percent(s.ci95.f1[0])} – ${percent(s.ci95.f1[1])}` : 'N/A'}</td></tr>)}
      </tbody></table></>}
    {data.decisions.length > 0 && <><h3>Quyết định theo từng thành phần (validation)</h3>
      <table className="v3-table"><thead><tr><th>Thành phần</th><th>ΔF1</th><th>ΔRecall</th><th>Kết luận</th></tr></thead><tbody>
        {data.decisions.map(d => <tr key={d.component}><td>{componentNames[d.component] ?? d.component}</td><td>{(d.f1_gain * 100).toFixed(2)} đ</td><td>{(d.recall_change * 100).toFixed(2)} đ</td><td className={d.kept ? 'kept' : 'dropped'}>{d.kept ? 'Giữ' : 'Bỏ'}</td></tr>)}
      </tbody></table></>}
    {data.learning_curve.length > 1 && <><h3>Learning curve (validation F1)</h3>
      <table className="v3-table"><tbody>{data.learning_curve.map(p => <tr key={p.documents}><td>{number(p.documents)} document</td><td><div className="bar" aria-hidden="true"><span style={{ width: `${(p.f1 / maxF1) * 100}%` }} /></div></td><td>{percent(p.f1)}</td></tr>)}</tbody></table></>}
    <h3>Tất cả thí nghiệm (validation, trung bình theo seed)</h3>
    <table className="v3-table"><thead><tr><th>Thí nghiệm</th><th>F1</th><th>±</th><th>Recall</th><th>Precision</th><th>Seed</th></tr></thead><tbody>
      {data.experiments.map(r => <tr key={`${r.exp}/${r.variant}`}><td>{r.exp} · {r.variant}</td><td>{percent(r.f1_mean)}</td><td className="ci">{(r.f1_std * 100).toFixed(2)}</td><td>{percent(r.recall_mean)}</td><td>{percent(r.precision_mean)}</td><td>{r.seeds.length}</td></tr>)}
    </tbody></table>
    {data.policy && <p className="panel-footnote">Hậu xử lý được chọn trên validation: {data.policy.selected_steps.join(', ') || 'không bước nào'}.</p>}
  </section>;
}
