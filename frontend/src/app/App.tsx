import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Navigate, NavLink, Route, Routes, useNavigate } from 'react-router-dom';
import { api, errorMessage } from '../lib/api';
import type { Example, Health } from '../lib/types';
import { Workspace } from '../pages/Workspace';
import { Evaluation } from '../pages/Evaluation';
import { useWorkspace } from './useWorkspace';
import { CircleHelp, FileCheck2, HardDrive, LockKeyhole, ShieldCheck } from 'lucide-react';
import { Modal } from '../components/Controls';
import { labelNames } from '../lib/types';

export function App() {
  return (
    <BrowserRouter>
      <Application />
    </BrowserRouter>
  );
}

function Application() {
  const navigate = useNavigate();
  const workspace = useWorkspace();
  const [confirmHome, setConfirmHome] = useState(false);
  const [workspaceRevision, setWorkspaceRevision] = useState(0);
  const [health, setHealth] = useState<Health | null>(null);
  const [healthError, setHealthError] = useState('');
  const [examples, setExamples] = useState<Example[]>([]);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    api
      .health(controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) {
          setHealth(r);
          setHealthError('');
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted) {
          setHealth(null);
          setHealthError(errorMessage(err));
        }
      });
    api
      .examples(controller.signal)
      .then((r) => {
        if (!controller.signal.aborted) setExamples(r);
      })
      .catch(() => undefined);
    return () => controller.abort();
  }, [revision]);
  const refreshHealth = useCallback(() => setRevision((v) => v + 1), []);
  const goHome = () => {
    setConfirmHome(false);
    workspace.changeText('', true);
    setWorkspaceRevision((value) => value + 1);
    navigate('/workspace');
    window.scrollTo({ top: 0, behavior: 'instant' });
  };
  return (
    <>
      <a className="skip-link" href="#main">
        Đến nội dung chính
      </a>
      <header className="topbar">
        <NavLink
          className="wordmark"
          to="/workspace"
          onClick={(event) => {
            if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)
              return;
            event.preventDefault();
            if (workspace.hasReviewChanges) setConfirmHome(true);
            else goHome();
          }}
        >
          <span className="brand-symbol">
            <ShieldCheck size={21} strokeWidth={1.8} />
          </span>
          Privacy Slate
        </NavLink>
        <nav aria-label="Điều hướng chính">
          <NavLink to="/workspace">Rà soát</NavLink>
          <NavLink to="/evaluation">Đánh giá</NavLink>
        </nav>
        <div className="shell-tools">
          <span className={`model ${health?.ready ? 'ok' : 'down'}`} role="status">
            <span className="status-dot" />
            {health?.ready
              ? 'Xử lý trên máy này'
              : health || healthError
                ? 'Chưa kết nối'
                : 'Đang kết nối…'}
          </span>
          <Modal
            title="Sử dụng Privacy Slate"
            description="Rà soát thông tin cá nhân trước khi chia sẻ tài liệu."
            trigger={
              <button type="button" className="help-button" aria-label="Trợ giúp">
                <CircleHelp size={17} />
                <span>Trợ giúp</span>
              </button>
            }
          >
            <div className="help-sections">
              <section>
                <h3>
                  <FileCheck2 size={18} />
                  Ba bước để bắt đầu
                </h3>
                <ol className="help-steps">
                  <li>
                    <strong>Thêm tài liệu</strong>
                    <p>
                      Dán văn bản hoặc chọn TXT, DOCX, PDF. Xem lại bản trích xuất trước khi phân
                      tích.
                    </p>
                  </li>
                  <li>
                    <strong>Rà soát từng vùng</strong>
                    <p>
                      Chọn giá trị để xem ngữ cảnh. Bỏ chọn để giữ nguyên, hoặc đánh dấu thêm phần
                      hệ thống bỏ sót.
                    </p>
                  </li>
                  <li>
                    <strong>Xem trước và xuất</strong>
                    <p>Chọn cách che và định dạng phù hợp. Đọc lại tệp đầu ra trước khi chia sẻ.</p>
                  </li>
                </ol>
              </section>
              <section>
                <h3>
                  <ShieldCheck size={18} />
                  Thông tin có thể phát hiện
                </h3>
                <p>
                  {(health?.supported_types ?? []).map((l) => labelNames[l]).join(', ') ||
                    'Kết nối máy chủ để xem danh sách được hỗ trợ.'}
                </p>
                <p>
                  Hỗ trợ tiếng Việt, tiếng Anh và nội dung trộn. Chưa nhận diện ngày sinh, mật khẩu
                  hoặc OTP. Không có kết quả không đồng nghĩa tài liệu không chứa thông tin nhạy
                  cảm.
                </p>
              </section>
              <section>
                <h3>
                  <HardDrive size={18} />
                  PDF scan và OCR
                </h3>
                <p>
                  PDF có chữ được đọc trực tiếp. PDF scan cần Tesseract cài trên máy, kèm gói tiếng
                  Việt (vie) và tiếng Anh (eng). Nếu chưa cài, hãy dùng DOCX hoặc PDF có thể chọn
                  được chữ.
                </p>
                <p>
                  Bản đọc bằng OCR hiện chỉ xuất được TXT. PDF xuất từ tài liệu có chữ là dạng ảnh,
                  không tìm kiếm được và không che chữ vốn nằm sẵn trong ảnh.
                </p>
              </section>
              <section>
                <h3>
                  <LockKeyhole size={18} />
                  Phiên riêng tư
                </h3>
                <p>
                  Nội dung được xử lý bởi máy chủ cục bộ, chỉ giữ trong bộ nhớ của phiên. Không lưu
                  lịch sử hay gửi nội dung ra dịch vụ bên ngoài. Tải lại trang sẽ kết thúc phiên
                  trên giao diện.
                </p>
              </section>
              <p>Trang Đánh giá có kết quả, phương pháp và giới hạn của hệ thống.</p>
            </div>
          </Modal>
        </div>
      </header>
      <main id="main">
        <Routes>
          <Route
            path="/workspace"
            element={
              <Workspace
                key={workspaceRevision}
                s={workspace}
                health={health}
                examples={examples}
                healthError={healthError}
                refreshHealth={refreshHealth}
              />
            }
          />
          <Route path="/evaluation" element={<Evaluation />} />
          <Route path="*" element={<Navigate to="/workspace" replace />} />
        </Routes>
      </main>
      <Modal
        open={confirmHome}
        onOpenChange={setConfirmHome}
        title="Về màn hình nhập tài liệu?"
        description="Nội dung, kết quả và các quyết định rà soát trong phiên này sẽ được đặt lại. Tệp gốc trên máy không bị thay đổi."
      >
        <div className="confirm-actions">
          <button type="button" className="btn" onClick={() => setConfirmHome(false)}>
            Quay lại
          </button>
          <button type="button" className="btn primary" onClick={goHome}>
            Tiếp tục
          </button>
        </div>
      </Modal>
    </>
  );
}
