import { useEffect, useState } from 'react';
import * as Tabs from '@radix-ui/react-tabs';
import {
  Activity,
  ArrowRight,
  BarChart3,
  BookOpen,
  History,
  LoaderCircle,
  RefreshCw,
} from 'lucide-react';
import { Notice } from '../components/Controls';
import { api, errorMessage } from '../lib/api';
import {
  labelNames,
  labels,
  number,
  percent,
  sensitivityNames,
  type DatasetReport,
  type EvaluationData,
  type Sensitivity,
} from '../lib/types';

const checkNames: Record<string, string> = {
  rules_version: 'phiên bản quy tắc',
  engine_sources: 'mã nguồn engine',
  en_model: 'model tiếng Anh',
  vi_model: 'model tiếng Việt',
  datasets: 'tập đánh giá',
};
const ci = (v?: [number, number]) => (v ? `${percent(v[0], 1)} – ${percent(v[1], 1)}` : '–');

function Results({ dataset, mode }: { dataset: DatasetReport; mode: Sensitivity }) {
  const result = dataset.modes[mode];
  return (
    <>
      <div className="headline">
        <div>
          <span>F1 tổng</span>
          <strong>{percent(result.micro.f1)}</strong>
          <small>Khoảng tin cậy 95%: {ci(result.micro.ci95_f1)}</small>
        </div>
        <div>
          <span>Precision · độ chính xác</span>
          <strong>{percent(result.micro.precision)}</strong>
        </div>
        <div>
          <span>Recall · mức tìm đủ</span>
          <strong>{percent(result.micro.recall)}</strong>
        </div>
        <div>
          <span>Chưa che hết</span>
          <strong>{number(result.not_fully_masked)}</strong>
          <small>trên {number(result.micro.gold)} thực thể thật</small>
        </div>
      </div>
      <div
        className="table-scroll"
        role="region"
        aria-label="Bảng kết quả theo loại thông tin"
        tabIndex={0}
      >
        <table className="data">
          <caption className="sr-only">
            Kết quả theo loại thông tin, {dataset.title}, chế độ {sensitivityNames[mode]}
          </caption>
          <thead>
            <tr>
              <th>Loại thông tin</th>
              <th className="num">Thực thể</th>
              <th className="num">Precision</th>
              <th className="num">Recall</th>
              <th className="num">F1</th>
              <th className="num">Bỏ sót</th>
              <th className="num">Nhận nhầm</th>
            </tr>
          </thead>
          <tbody>
            {labels
              .filter((l) => result[l])
              .map((l) => {
                const r = result[l]!;
                return (
                  <tr key={l}>
                    <th scope="row">{labelNames[l]}</th>
                    <td className="num">{number(r.gold)}</td>
                    <td className="num">{percent(r.precision)}</td>
                    <td className="num">{percent(r.recall)}</td>
                    <td className="num strong">{percent(r.f1)}</td>
                    <td className="num">{number(r.fn)}</td>
                    <td className="num">{number(r.fp)}</td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>
      <p className="table-hint">
        Vuốt ngang trong bảng để xem các cột còn lại <ArrowRight size={12} />
      </p>
      <div className="metric-definitions">
        <span>
          <strong>Precision:</strong> Trong các vùng tìm thấy, bao nhiêu vùng đúng.
        </span>
        <span>
          <strong>Recall:</strong> Trong các vùng cần tìm, tìm được bao nhiêu.
        </span>
      </div>
      {dataset.ablation && (
        <details className="sub">
          <summary>So sánh có và không có model tiếng Việt</summary>
          <div
            className="table-scroll"
            role="region"
            aria-label="So sánh model tiếng Việt"
            tabIndex={0}
          >
            <table className="data">
              <thead>
                <tr>
                  <th>Cấu hình (Cân bằng)</th>
                  <th>F1 tên người</th>
                  <th>F1 tổng</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(dataset.ablation).map(([key, r]) => (
                  <tr key={key}>
                    <th scope="row">{key}</th>
                    <td>{percent(r.PERSON?.f1)}</td>
                    <td>{percent(r.micro.f1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </>
  );
}

export function Evaluation() {
  const [data, setData] = useState<EvaluationData | null>(null);
  const [error, setError] = useState('');
  const [datasetId, setDatasetId] = useState('');
  const [historyId, setHistoryId] = useState('');
  const [mode, setMode] = useState<Sensitivity>('balanced');
  const [revision, setRevision] = useState(0);
  const [section, setSection] = useState('current');
  useEffect(() => {
    const controller = new AbortController();
    setError('');
    setData(null);
    api
      .evaluation(controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) {
          setData(r);
          setDatasetId(
            r.report?.datasets.find((d) => d.language === 'vi')?.id ??
              r.report?.datasets[0]?.id ??
              '',
          );
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) setError(errorMessage(err));
      });
    return () => controller.abort();
  }, [revision]);
  if (error)
    return (
      <div className="evaluation">
        <div className="panel report-state">
          <h1>Không tải được báo cáo</h1>
          <Notice tone="error" live>
            {error}
          </Notice>
          <button type="button" className="btn" onClick={() => setRevision((v) => v + 1)}>
            <RefreshCw size={16} />
            Thử lại
          </button>
        </div>
      </div>
    );
  if (!data)
    return (
      <div className="evaluation">
        <p role="status">
          <LoaderCircle className="spin" size={17} /> Đang tải báo cáo đánh giá…
        </p>
      </div>
    );
  const report = data.report;
  const latest =
    report?.datasets.filter(
      (d, index, all) => all.findIndex((x) => x.language === d.language) === index,
    ) ?? [];
  const historical = report?.datasets.filter((d) => !latest.some((x) => x.id === d.id)) ?? [];
  const dataset = latest.find((d) => d.id === datasetId) ?? latest[0];
  const historicalDataset = historical.find((d) => d.id === historyId) ?? historical[0];
  return (
    <div className="evaluation">
      <header className="page-head">
        <div className="eyebrow">
          <Activity size={14} />
          Hiệu quả và giới hạn
        </div>
        <h1>Đánh giá hệ thống</h1>
        <p>
          Kết quả theo từng ngôn ngữ và loại thông tin. Những con số này đo khả năng phát hiện trên
          tập dữ liệu, không bảo đảm một tài liệu cụ thể đã được che hết.
        </p>
      </header>
      {data.status === 'current' && report && (
        <Notice tone="success">
          <strong>Báo cáo khớp với hệ thống đang chạy</strong>
          <p>
            Đo ngày {new Date(report.evaluated_at_utc).toLocaleDateString('vi-VN')} ·{' '}
            {data.models.rules}
          </p>
        </Notice>
      )}
      <Tabs.Root value={section} onValueChange={setSection}>
        <Tabs.List className="evaluation-tabs" aria-label="Nội dung đánh giá">
          <Tabs.Trigger value="current">
            <BarChart3 size={15} /> Hiện tại
          </Tabs.Trigger>
          <Tabs.Trigger value="history">
            <History size={15} /> Lịch sử
          </Tabs.Trigger>
          <Tabs.Trigger value="method">
            <BookOpen size={15} /> Phương pháp
          </Tabs.Trigger>
        </Tabs.List>
        <Tabs.Content value="current" className="evaluation-content">
          {data.status !== 'current' && (
            <section className="panel report-state">
              <h2>
                {data.status === 'stale' ? 'Báo cáo cần được cập nhật' : 'Chưa có báo cáo hiện tại'}
              </h2>
              <Notice tone="warning">
                {data.status === 'stale'
                  ? `Báo cáo không khớp ${Object.entries(data.checks)
                      .filter(([, ok]) => !ok)
                      .map(([key]) => checkNames[key] ?? key)
                      .join(', ')}. Số liệu hiện tại được ẩn để tránh dùng nhầm.`
                  : 'Chưa có số liệu cho hệ thống đang chạy. Không sử dụng kết quả cũ để thay thế.'}
              </Notice>
              <p className="text-small">
                Người quản trị có thể tạo báo cáo bằng{' '}
                <code>backend/scripts/evaluate_current.py</code>.
              </p>
              <button type="button" className="btn" onClick={() => setRevision((v) => v + 1)}>
                <RefreshCw size={16} />
                Tải lại báo cáo
              </button>
            </section>
          )}
          {report && dataset && (
            <section className="panel block" aria-labelledby="results-heading">
              <div className="block-head">
                <div>
                  <h2 id="results-heading">Kết quả hiện hành</h2>
                  <p>Tách riêng ngôn ngữ để tránh so sánh khác tập dữ liệu.</p>
                </div>
              </div>
              <div className="dataset-controls">
                <label className="field">
                  <span>Ngôn ngữ và tập đánh giá</span>
                  <select value={dataset.id} onChange={(e) => setDatasetId(e.target.value)}>
                    {latest.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.title}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Chế độ phát hiện</span>
                  <select value={mode} onChange={(e) => setMode(e.target.value as Sensitivity)}>
                    {(['precision', 'balanced', 'recall'] as Sensitivity[]).map((m) => (
                      <option key={m} value={m}>
                        {sensitivityNames[m]}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <p className="dataset-context">
                {number(dataset.documents)} văn bản ·{' '}
                {dataset.independent
                  ? 'Khóa trước lần đánh giá này; nay đã xem'
                  : 'Kiểm tra hồi quy trên dữ liệu đã xem'}{' '}
                · Nội dung đánh giá tổng hợp, chưa đại diện đầy đủ văn bản thật.
              </p>
              <Results dataset={dataset} mode={mode} />
            </section>
          )}
        </Tabs.Content>
        <Tabs.Content value="history" className="evaluation-content">
          {data.history && (
            <section className="panel block">
              <div className="block-head">
                <div>
                  <h2>So sánh v2 và v3</h2>
                  <p>{data.history.dataset}, chế độ Cân bằng.</p>
                </div>
              </div>
              <div
                className="table-scroll"
                role="region"
                aria-label="Bảng so sánh v2 và v3"
                tabIndex={0}
              >
                <table className="data">
                  <thead>
                    <tr>
                      <th>Hệ thống</th>
                      <th className="num">Precision</th>
                      <th className="num">Recall</th>
                      <th className="num">F1</th>
                      <th className="num">CI 95% F1</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.history.rows.map((r) => (
                      <tr key={r.name}>
                        <th scope="row">{r.name}</th>
                        <td className="num">{percent(r.precision)}</td>
                        <td className="num">{percent(r.recall)}</td>
                        <td className="num strong">{percent(r.f1)}</td>
                        <td className="num">{ci(r.ci95_f1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="table-hint">
                Vuốt ngang trong bảng để xem thêm cột <ArrowRight size={12} />
              </p>
              <p className="note">{data.history.note}</p>
              {data.history.paired_f1 && (
                <p className="note">
                  v3 − v2: +{number(Number((data.history.paired_f1.delta * 100).toFixed(2)))} điểm
                  F1; khoảng tin cậy 95%:{' '}
                  {(data.history.paired_f1.ci95[0] * 100).toLocaleString('vi-VN', {
                    maximumFractionDigits: 2,
                  })}{' '}
                  –{' '}
                  {(data.history.paired_f1.ci95[1] * 100).toLocaleString('vi-VN', {
                    maximumFractionDigits: 2,
                  })}{' '}
                  điểm, paired bootstrap trên cùng văn bản.
                </p>
              )}
            </section>
          )}
          {historicalDataset && (
            <section className="panel block">
              <h2>Các tập đánh giá trước</h2>
              <label className="field">
                <span>Tập dữ liệu đã xem</span>
                <select value={historicalDataset.id} onChange={(e) => setHistoryId(e.target.value)}>
                  {historical.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.title}
                    </option>
                  ))}
                </select>
              </label>
              <p className="note">
                Các số dưới đây đo engine đang chạy trên tập cũ đã xem, không phải số của engine ở
                thời điểm phát hành trước.
              </p>
              <Results dataset={historicalDataset} mode="balanced" />
            </section>
          )}
          {!data.history && !historicalDataset && (
            <Notice>Chưa có dữ liệu lịch sử để hiển thị.</Notice>
          )}
        </Tabs.Content>
        <Tabs.Content value="method" className="evaluation-content">
          <section className="panel block">
            <h2>Dữ liệu và phương pháp</h2>
            <dl className="facts">
              <div>
                <dt>Dữ liệu tiếng Anh</dt>
                <dd>
                  {data.dataset_manifest ? (
                    <>
                      NVIDIA Nemotron-PII · {data.dataset_manifest.license_from_dataset_card} ·
                      revision <code>{data.dataset_manifest.revision.slice(0, 10)}</code>. Văn bản
                      tổng hợp từ một nguồn, chưa đo trên văn bản thật.
                    </>
                  ) : (
                    'Chưa có manifest dữ liệu.'
                  )}
                </dd>
              </div>
              {data.training && (
                <div>
                  <dt>Huấn luyện model tiếng Anh</dt>
                  <dd>
                    {number(data.training.train_documents)} văn bản train,{' '}
                    {number(data.training.validation_documents)} validation. F1 validation{' '}
                    {percent(data.training.validation_f1)} · seed {data.training.seed}. spaCy tự
                    train từ đầu: hash embedding, FastText tự train, CNN và NER transition-based.
                  </dd>
                </div>
              )}
              <div>
                <dt>Xử lý tiếng Việt</dt>
                <dd>
                  {data.vi_training ? (
                    <>
                      Model tự train trên {number(data.vi_training.data.files.train.documents)} văn
                      bản tổng hợp. F1 trên dev tổng hợp{' '}
                      {percent(data.vi_training.synthetic_dev_f1)} không phản ánh chất lượng trên
                      văn bản thật.
                    </>
                  ) : (
                    'Dùng quy tắc cho tên người, thông tin liên hệ, địa chỉ và các định danh có tín hiệu ngữ cảnh. Không dùng model tiếng Việt đã thử nghiệm.'
                  )}
                </dd>
              </div>
              <div>
                <dt>Tập đánh giá tiếng Việt và nội dung trộn</dt>
                <dd>
                  Do Claude soạn và gán nhãn, thông tin là giả. Cùng một tác giả viết dữ liệu và quy
                  tắc nên kết quả có thể lạc quan. Khóa tập trước khi chấm chỉ mô tả lần đánh giá
                  đó; sau khi chấm, tập đã được xem và cần tập mới cho lần phát triển tiếp theo.
                </dd>
              </div>
            </dl>
          </section>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
