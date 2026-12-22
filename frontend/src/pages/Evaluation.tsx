import { useEffect, useState } from 'react';
import { LoaderCircle } from 'lucide-react';
import { api, errorMessage } from '../lib/api';
import { labelNames, labels, number, percent, sensitivityNames, type EvaluationData, type Sensitivity } from '../lib/types';

const componentNames: Record<string, string> = { aux_labels: 'Nhãn phụ (LOC, ORG…)', static_vectors: 'Word vectors tự train', pretrain: 'Tự pretrain tok2vec', schedule: 'Warmup + giảm learning rate', augmentation: 'Tăng cường dữ liệu' };
const checkNames: Record<string, string> = { rules_version: 'phiên bản quy tắc', engine_sources: 'mã nguồn engine', en_model: 'model tiếng Anh', vi_model: 'model tiếng Việt', datasets: 'tập đánh giá' };
const ci = (v?: [number, number]) => v ? `${percent(v[0], 1)} – ${percent(v[1], 1)}` : '–';
const short = (v: string | null) => v ?? "không dùng";

export function Evaluation() {
  const [data, setData] = useState<EvaluationData | null>(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState(0);
  const [mode, setMode] = useState<Sensitivity>('balanced');
  useEffect(() => {
    const controller = new AbortController();
    api.evaluation(controller.signal).then(r => { if (!controller.signal.aborted) setData(r); }).catch(err => { if (!controller.signal.aborted) setError(errorMessage(err)); });
    return () => controller.abort();
  }, []);
  if (error) return <div className="page"><p className="error-text" role="alert">{error}</p></div>;
  if (!data) return <div className="page"><p role="status" className="muted"><LoaderCircle className="spin" size={15} /> Đang tải báo cáo…</p></div>;
  const report = data.report;
  const dataset = report?.datasets[tab];
  const result = dataset?.modes[mode];
  return <div className="page evaluation">
    <header className="page-head">
      <h1>Đánh giá</h1>
      <p className="muted">Model tiếng Anh <code>{short(data.models.en)}</code> · model tiếng Việt <code>{short(data.models.vi)}</code> · quy tắc <code>{data.models.rules}</code></p>
      {data.status === 'current' && report && <p className="badge ok">Báo cáo khớp với hệ thống đang chạy · đo ngày {new Date(report.evaluated_at_utc).toLocaleDateString('vi-VN')}</p>}
      {data.status === 'stale' && <p className="badge warn">Báo cáo không khớp {Object.entries(data.checks).filter(([, ok]) => !ok).map(([k]) => checkNames[k] ?? k).join(', ')} đang chạy, nên không hiển thị số liệu. Hãy chạy lại <code>backend/scripts/evaluate_current.py</code>.</p>}
      {data.status === 'missing' && <p className="badge warn">Chưa có báo cáo cho hệ thống hiện tại. Không có số liệu thay thế.</p>}
    </header>

    {report && dataset && result && <section className="block" aria-labelledby="current-title">
      <div className="block-head">
        <h2 id="current-title">Kết quả hiện hành</h2>
        <div className="segmented" role="group" aria-label="Độ nhạy">{(['precision', 'balanced', 'recall'] as Sensitivity[]).map(m => <button key={m} type="button" aria-pressed={mode === m} onClick={() => setMode(m)}>{sensitivityNames[m]}</button>)}</div>
      </div>
      <div className="tabs" role="tablist" aria-label="Tập đánh giá">{report.datasets.map((d, i) => <button key={d.id} role="tab" type="button" aria-selected={tab === i} onClick={() => setTab(i)}>{d.title}</button>)}</div>
      <div className="headline">
        <div><span>F1 tổng</span><strong>{percent(result.micro.f1)}</strong><small>CI 95%: {ci(result.micro.ci95_f1)}</small></div>
        <div><span>Precision</span><strong>{percent(result.micro.precision)}</strong></div>
        <div><span>Recall</span><strong>{percent(result.micro.recall)}</strong></div>
        <div><span>Chưa che hết</span><strong>{number(result.not_fully_masked)}</strong><small>trên {number(result.micro.gold)} thực thể</small></div>
      </div>
      <table className="data">
        <caption className="sr-only">Kết quả theo loại thông tin, {dataset.title}, chế độ {sensitivityNames[mode]}</caption>
        <thead><tr><th>Loại</th><th className="num">Thực thể</th><th className="num">Precision</th><th className="num">Recall</th><th className="num">F1</th><th className="num">Bỏ sót</th><th className="num">Nhận nhầm</th></tr></thead>
        <tbody>{labels.filter(l => result[l]).map(l => { const r = result[l]!; return <tr key={l}><th scope="row">{labelNames[l]}</th><td className="num">{number(r.gold)}</td><td className="num">{percent(r.precision)}</td><td className="num">{percent(r.recall)}</td><td className="num strong">{percent(r.f1)}</td><td className="num">{number(r.fn)}</td><td className="num">{number(r.fp)}</td></tr>; })}</tbody>
      </table>
      <p className="note">{number(dataset.documents)} văn bản. {dataset.note}{dataset.independent ? '' : ' Không phải ước lượng độc lập.'} {result.other_label_predictions > 0 && `Ngoài ra có ${number(result.other_label_predictions)} vùng thuộc loại mà tập này không gán nhãn (ví dụ số tài khoản trong dữ liệu tiếng Anh); chúng không được tính là đúng hay sai.`}</p>
      {dataset.ablation && <details className="sub"><summary>So sánh có và không có model tiếng Việt</summary>
        <table className="data"><thead><tr><th>Cấu hình (Cân bằng)</th><th className="num">F1 tên người</th><th className="num">F1 tổng</th></tr></thead>
          <tbody>{Object.entries(dataset.ablation).map(([k, r]) => <tr key={k}><th scope="row">{k}</th><td className="num">{percent(r.PERSON?.f1)}</td><td className="num">{percent(r.micro.f1)}</td></tr>)}</tbody></table></details>}
      {report.examples && report.examples.filter(e => e.dataset === dataset.id).length > 0 && <details className="sub"><summary>Ví dụ lỗi còn lại</summary><ul className="errors">
        {report.examples.filter(e => e.dataset === dataset.id).slice(0, 8).map((e, i) => <li key={i}><b>{e.kind === 'missed' ? 'Bỏ sót' : 'Nhận nhầm'} · {labelNames[e.label]}</b> “{e.value}” <span className="muted">— {e.context}</span></li>)}</ul></details>}
    </section>}

    {data.history && <section className="block" aria-labelledby="history-title">
      <h2 id="history-title">So sánh v2 và v3</h2>
      <p className="muted">{data.history.dataset}, chế độ Cân bằng. {data.history.note}</p>
      <table className="data"><thead><tr><th>Hệ thống</th><th className="num">Precision</th><th className="num">Recall</th><th className="num">F1</th><th className="num">CI 95% F1</th></tr></thead>
        <tbody>{data.history.rows.map(r => <tr key={r.name}><th scope="row">{r.name}</th><td className="num">{percent(r.precision)}</td><td className="num">{percent(r.recall)}</td><td className="num strong">{percent(r.f1)}</td><td className="num">{ci(r.ci95_f1)}</td></tr>)}</tbody></table>
      {data.history.paired_f1 && <p className="note">Chênh lệch v3 − v2: +{(data.history.paired_f1.delta * 100).toFixed(2)} điểm F1 (CI 95% {(data.history.paired_f1.ci95[0] * 100).toFixed(2)} đến {(data.history.paired_f1.ci95[1] * 100).toFixed(2)}, paired bootstrap trên cùng văn bản).</p>}
    </section>}

    <details className="block"><summary><h2>Dữ liệu và huấn luyện</h2></summary>
      <dl className="facts">
        <div><dt>Dữ liệu tiếng Anh</dt><dd>{data.dataset_manifest ? <>NVIDIA Nemotron-PII ({data.dataset_manifest.license_from_dataset_card}), revision <code>{data.dataset_manifest.revision.slice(0, 10)}</code></> : '–'}</dd></div>
        {data.training && <div><dt>Model tiếng Anh</dt><dd>{number(data.training.train_documents)} văn bản train, {number(data.training.validation_documents)} validation; F1 validation {percent(data.training.validation_f1)}; seed {data.training.seed}{data.training.train_seconds ? `; ${Math.round(data.training.train_seconds / 60)} phút GPU` : ''}. spaCy tự train từ đầu: hash embedding + FastText tự train, CNN 4 lớp, NER transition-based.</dd></div>}
        <div><dt>Model tiếng Việt</dt><dd>{data.vi_training ? <>{number(data.vi_training.data.files.train.documents)} văn bản tổng hợp, tự train từ đầu trên CPU ({Math.round(data.vi_training.train_seconds / 60)} phút), chỉ nhận tên người. F1 trên tập tổng hợp ({percent(data.vi_training.synthetic_dev_f1)}) không phản ánh văn bản thật.</> : 'Không dùng. Tên người tiếng Việt được nhận bằng quy tắc (họ phổ biến, nhãn trường, danh xưng).'}</dd></div>
        <div><dt>Tập đánh giá tiếng Việt</dt><dd>Do Claude soạn và gán nhãn thủ công, mọi tên và số đều là giả; khóa manifest trước khi chấm. Tập nhỏ nên khoảng tin cậy rộng.</dd></div>
      </dl>
    </details>

    {data.experiments.rows.length > 0 && <details className="block"><summary><h2>Thí nghiệm v3 ({data.experiments.rows.length} cấu hình)</h2></summary>
      <table className="data"><thead><tr><th>Thành phần</th><th className="num">ΔF1 validation</th><th>Quyết định</th></tr></thead>
        <tbody>{data.experiments.decisions.map(d => <tr key={d.component}><th scope="row">{componentNames[d.component] ?? d.component}</th><td className="num">{(d.f1_gain * 100).toFixed(2)} điểm</td><td>{d.kept ? 'Giữ' : 'Bỏ'}</td></tr>)}</tbody></table>
      <table className="data"><thead><tr><th>Thí nghiệm</th><th className="num">F1 validation</th><th className="num">± (độ lệch)</th><th className="num">Seed</th></tr></thead>
        <tbody>{data.experiments.rows.map(r => <tr key={`${r.exp}/${r.variant}`}><th scope="row">{r.exp} · {r.variant}</th><td className="num">{percent(r.f1)}</td><td className="num">{(r.f1_std * 100).toFixed(2)}</td><td className="num">{r.seeds}</td></tr>)}</tbody></table>
    </details>}

    <details className="block"><summary><h2>Giới hạn đã biết</h2></summary>
      <ul className="plain">
        <li>F1 đo chất lượng phát hiện trên tập đánh giá, không phải mức độ an toàn của một văn bản cụ thể.</li>
        <li>Dữ liệu tiếng Anh là văn bản tổng hợp từ một nguồn; chưa đo trên văn bản thật.</li>
        <li>Tập tiếng Việt và tập trộn nhỏ, do một tác giả AI viết; quy tắc được phát triển trên một tập dev riêng.</li>
        <li>Chưa nhận diện địa chỉ, ngày sinh, mật khẩu, mã OTP. Nhóm số chỉ được nhận khi có nhãn trường hoặc đầu số hợp lệ.</li>
        <li>Với tệp tải lên, ứng dụng chỉ che trên văn bản trích xuất; tệp gốc không bị sửa.</li>
      </ul>
    </details>
  </div>;
}
