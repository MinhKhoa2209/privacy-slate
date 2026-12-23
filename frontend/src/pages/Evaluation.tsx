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
  rules_version: 'rules version',
  engine_sources: 'engine code',
  en_model: 'model',
  datasets: 'test sets',
};
const ci = (v?: [number, number]) => (v ? `${percent(v[0], 1)} – ${percent(v[1], 1)}` : '–');

function Results({ dataset, mode }: { dataset: DatasetReport; mode: Sensitivity }) {
  const result = dataset.modes[mode];
  return (
    <>
      <div className="headline">
        <div>
          <span>Overall F1</span>
          <strong>{percent(result.micro.f1)}</strong>
          <small>95% confidence interval: {ci(result.micro.ci95_f1)}</small>
        </div>
        <div>
          <span>Precision</span>
          <strong>{percent(result.micro.precision)}</strong>
        </div>
        <div>
          <span>Recall</span>
          <strong>{percent(result.micro.recall)}</strong>
        </div>
        <div>
          <span>Not fully masked</span>
          <strong>{number(result.not_fully_masked)}</strong>
          <small>of {number(result.micro.gold)} annotated items</small>
        </div>
      </div>
      <div
        className="table-scroll"
        role="region"
        aria-label="Results by type of information"
        tabIndex={0}
      >
        <table className="data">
          <caption className="sr-only">
            Results by type of information, {dataset.title}, {sensitivityNames[mode]} mode
          </caption>
          <thead>
            <tr>
              <th>Type</th>
              <th className="num">Items</th>
              <th className="num">Precision</th>
              <th className="num">Recall</th>
              <th className="num">F1</th>
              <th className="num">Missed</th>
              <th className="num">False alarms</th>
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
        Swipe the table to see the other columns <ArrowRight size={12} />
      </p>
      <div className="metric-definitions">
        <span>
          <strong>Precision:</strong> Of the items found, how many are correct.
        </span>
        <span>
          <strong>Recall:</strong> Of the items to find, how many were found.
        </span>
      </div>
    </>
  );
}

export function Evaluation() {
  const [data, setData] = useState<EvaluationData | null>(null);
  const [error, setError] = useState('');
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
          <h1>The report could not be loaded</h1>
          <Notice tone="error" live>
            {error}
          </Notice>
          <button type="button" className="btn" onClick={() => setRevision((v) => v + 1)}>
            <RefreshCw size={16} />
            Retry
          </button>
        </div>
      </div>
    );
  if (!data)
    return (
      <div className="evaluation">
        <p role="status">
          <LoaderCircle className="spin" size={17} /> Loading the evaluation report…
        </p>
      </div>
    );
  const report = data.report;
  // The first dataset describes the running system; the others are earlier sets scored again.
  const [dataset, ...historical] = report?.datasets ?? [];
  const historicalDataset = historical.find((d) => d.id === historyId) ?? historical[0];
  return (
    <div className="evaluation">
      <header className="page-head">
        <div className="eyebrow">
          <Activity size={14} />
          Results and limits
        </div>
        <h1>System evaluation</h1>
        <p>
          Results for each type of information. These numbers measure detection on a test set; they do not guarantee that a particular document is fully masked.
        </p>
      </header>
      {data.status === 'current' && report && (
        <Notice tone="success">
          <strong>This report matches the running system</strong>
          <p>
            Measured on {new Date(report.evaluated_at_utc).toLocaleDateString('en-US', { dateStyle: 'medium' })} ·{' '}
            {data.models.rules}
          </p>
        </Notice>
      )}
      <Tabs.Root value={section} onValueChange={setSection}>
        <Tabs.List className="evaluation-tabs" aria-label="Evaluation sections">
          <Tabs.Trigger value="current">
            <BarChart3 size={15} /> Current
          </Tabs.Trigger>
          <Tabs.Trigger value="history">
            <History size={15} /> History
          </Tabs.Trigger>
          <Tabs.Trigger value="method">
            <BookOpen size={15} /> Method
          </Tabs.Trigger>
        </Tabs.List>
        <Tabs.Content value="current" className="evaluation-content">
          {data.status !== 'current' && (
            <section className="panel report-state">
              <h2>
                {data.status === 'stale' ? 'The report needs an update' : 'No current report'}
              </h2>
              <Notice tone="warning">
                {data.status === 'stale'
                  ? `The report does not match the ${Object.entries(data.checks)
                      .filter(([, ok]) => !ok)
                      .map(([key]) => checkNames[key] ?? key)
                      .join(', ')}. Its numbers are hidden so they are not misread.`
                  : 'There are no numbers for the running system yet, and older results are not shown in their place.'}
              </Notice>
              <p className="text-small">
                Create the report with{' '}
                <code>backend/scripts/evaluate_current.py</code>.
              </p>
              <button type="button" className="btn" onClick={() => setRevision((v) => v + 1)}>
                <RefreshCw size={16} />
                Reload report
              </button>
            </section>
          )}
          {report && dataset && (
            <section className="panel block" aria-labelledby="results-heading">
              <div className="block-head">
                <div>
                  <h2 id="results-heading">Current results</h2>
                  <p>Measured on documents the model never saw in training.</p>
                </div>
              </div>
              <div className="dataset-controls">
                <label className="field">
                  <span>Detection mode</span>
                  <select value={mode} onChange={(e) => setMode(e.target.value as Sensitivity)}>
                    {(['balanced', 'recall'] as Sensitivity[]).map((m) => (
                      <option key={m} value={m}>
                        {sensitivityNames[m]}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <p className="dataset-context">
                {dataset.title} · {number(dataset.documents)} documents ·{' '}
                {dataset.independent
                  ? 'Locked before training and scored once'
                  : 'Regression check on a set scored before'}{' '}
                · Synthetic text; real documents can be harder.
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
                  <h2>v2 and v3 compared</h2>
                  <p>{data.history.dataset}, Balanced mode.</p>
                </div>
              </div>
              <div
                className="table-scroll"
                role="region"
                aria-label="v2 and v3 comparison table"
                tabIndex={0}
              >
                <table className="data">
                  <thead>
                    <tr>
                      <th>System</th>
                      <th className="num">Precision</th>
                      <th className="num">Recall</th>
                      <th className="num">F1</th>
                      <th className="num">95% CI of F1</th>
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
                Swipe the table to see more columns <ArrowRight size={12} />
              </p>
              <p className="note">{data.history.note}</p>
              {data.history.paired_f1 && (
                <p className="note">
                  v3 − v2: +{number(Number((data.history.paired_f1.delta * 100).toFixed(2)))} F1 points; 95% confidence interval{' '}
                  {(data.history.paired_f1.ci95[0] * 100).toLocaleString('en-US', {
                    maximumFractionDigits: 2,
                  })}{' '}
                  –{' '}
                  {(data.history.paired_f1.ci95[1] * 100).toLocaleString('en-US', {
                    maximumFractionDigits: 2,
                  })}{' '}
                  points, paired bootstrap on the same documents.
                </p>
              )}
            </section>
          )}
          {historicalDataset && (
            <section className="panel block">
              <h2>Earlier test sets</h2>
              <label className="field">
                <span>Test set scored before</span>
                <select value={historicalDataset.id} onChange={(e) => setHistoryId(e.target.value)}>
                  {historical.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.title}
                    </option>
                  ))}
                </select>
              </label>
              <p className="note">
                These numbers measure the running system on an older set, not the system of that time.
              </p>
              <Results dataset={historicalDataset} mode="balanced" />
            </section>
          )}
          {!data.history && !historicalDataset && (
            <Notice>There is no history to show.</Notice>
          )}
        </Tabs.Content>
        <Tabs.Content value="method" className="evaluation-content">
          <section className="panel block">
            <h2>Data and method</h2>
            <dl className="facts">
              <div>
                <dt>Data</dt>
                <dd>
                  {data.dataset_manifest ? (
                    <>
                      NVIDIA Nemotron-PII · {data.dataset_manifest.license_from_dataset_card} ·
                      revision <code>{data.dataset_manifest.revision.slice(0, 10)}</code>. English
                      documents generated for research; every person in them is fictional.
                    </>
                  ) : (
                    'The dataset manifest is missing.'
                  )}
                </dd>
              </div>
              {data.training && (
                <div>
                  <dt>Model</dt>
                  <dd>
                    A spaCy named-entity recognizer trained from scratch, without pretrained
                    weights: hash embeddings and self-trained FastText vectors, a convolutional
                    encoder and a transition-based parser. {number(data.training.train_documents)}{' '}
                    training documents, {number(data.training.validation_documents)} for validation
                    (F1 {percent(data.training.validation_f1)}), seed {data.training.seed}.
                  </dd>
                </div>
              )}
              <div>
                <dt>Test protocol</dt>
                <dd>
                  The test set shares no document with training or validation. It was locked before
                  training and scored once, after the model and rules were frozen. An item counts as
                  correct only when its start, end and type all match.
                </dd>
              </div>
              <div>
                <dt>Limits</dt>
                <dd>
                  English only. The documents are synthetic, so real files can be harder. Names from
                  under-represented origins are missed more often.
                </dd>
              </div>
            </dl>
          </section>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
