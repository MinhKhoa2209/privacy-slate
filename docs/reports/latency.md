# Độ trễ HTTP trên CPU

Model `ner-6e39eb3b0f24`; 30 request mỗi endpoint/kích thước, sau 3 request warm-up.

| Ký tự | Analyze p50 | Analyze p95 | Render p50 | Render p95 |
|---|---:|---:|---:|---:|
| 1000 | 20.98 ms | 41.50 ms | 2.89 ms | 22.83 ms |
| 3000 | 48.53 ms | 66.31 ms | 3.21 ms | 20.64 ms |

Đo một client nối tiếp qua loopback; gồm HTTP, JSON, inference và resolver. Máy/phiên bản và từng lần đo nằm trong `latency.json`. Đây là hai đoạn synthetic lặp, không phải phân phối văn bản thực tế hay cam kết SLA. Mục tiêu ban đầu p95 dưới 2 giây được đối chiếu bằng trường `target_p95_below_2000ms_met` trong JSON.
