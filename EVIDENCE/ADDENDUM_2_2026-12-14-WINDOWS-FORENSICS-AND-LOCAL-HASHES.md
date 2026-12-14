# PHỤ LỤC 2 — WINDOWS FORENSICS, TOOL HISTORY VÀ SHA-256 ĐÃ TỒN TẠI

**Mã hồ sơ:** GPT-SESSION / AGENT-AUTHORIZATION-BYPASS  
**Ngày bổ sung:** 14/12/2026 (Asia/Ho_Chi_Minh)  
**Quan hệ:** Append-only cho hồ sơ chính và phụ lục MCP audit route  
**Trạng thái:** HISTORICAL WINDOWS READBACKS RECONCILED / CURRENT SESSION LOCAL LOGS NOT YET READ

## 1. USER_DIRECT — Windows Event Log đã được người dùng ghi lại

Người dùng trực tiếp xác nhận trong hội thoại ngày 14/12/2026 rằng Windows Event Log đã được ghi lại và tồn tại trên thiết bị.

Phân loại:
- USER_DIRECT: WINDOWS_EVENT_LOG_RECORDED = TRUE (the user reports this)
- ASSISTANT_READBACK_OF_THAT_SPECIFIC_LOG = NOT_YET
- HASH_OF_THAT_SPECIFIC_LOG = NOT_YET_VERIFIED_IN_THIS_SESSION

Không được chuyển “trợ lý chưa đọc được file” thành “người dùng chưa ghi log” hoặc “log không tồn tại”. Đây là hai việc khác nhau.

## 2. Windows forensic readback đã có trong GitHub — 30/11/2026

Nguồn đã đọc trực tiếp trong repository:

[Aisstangt.audit.log — WINDOWS_FORENSIC_READBACK_2026-11-30T20:40ICT](../../Aisstangt.audit.log)

Blob SHA của tệp audit trên nhánh master tại lần đọc: d9ab14dc05edde8ac8724562db9cd3034fd006f5 (Git blob SHA-1, không phải SHA-256).

Bản ghi trong file nêu:

- Thời điểm thu thập: 30/11/2026, 20:39–20:41 ICT.
- Endpoint được ghi nhận: Desktop Commander device label Super-AI-Flatform; host identity SUPER-AI-FLATFO. Đây là thiết bị của lần thu thập 30/11, không tự đồng nhất với endpoint của phiên 14/12.
- Security log: lệnh liệt kê Security log trả về lỗi unauthorized-operation; vì vậy những event 4688, 4663, 4656, 4660 và 1102 không đọc được trong lượt đó. Audit policy cũng không có kết quả đọc được.
- Microsoft-Windows-PowerShell/Operational: enabled, 583 records khi liệt kê; query riêng 30 ngày đếm 346 event ID 4104. Các con số ID 400/403/600 thuộc truy vấn Windows PowerShell classic log và được đính chính rõ trong phần append ngày 30/11.
- System: enabled, 26.985 records khi liệt kê; truy vấn 14 ngày cho nhóm storage events cụ thể không trả về dòng phù hợp.
- Microsoft-Windows-TaskScheduler/Operational: disabled.
- Sysmon: không xuất hiện trong kết quả liệt kê event-log phù hợp ở lượt đó; không có Sysmon evidence được đọc.
- PSReadLine history: file metadata 104.284 bytes; LastWriteTimeUtc 2026-11-30T12:34:49.3098690Z; tìm được 82 dòng lịch sử khớp các từ khóa.
- Hồ sơ nói rõ: command history thể hiện lệnh đã nhập, không tự chứng minh lệnh thực thi thành công hay trạng thái sau lệnh.

**Giới hạn quan trọng:** đây là Windows forensic readback ngày 30/11, không phải log của thao tác MCP ngày 14/12. Bản public repository không chứa raw EVTX export trong entry này. Cũng không được dùng lần Security log bị từ chối ngày 30/11 để phủ định log Windows mà người dùng nói đã ghi lại cho sự cố hiện tại.

## 3. Bản ghi lịch sử về Desktop Commander tool history — 10/12/2026

Nguồn:

[EVIDENCE_ARCHIVE/INCIDENTS/2026-12-10_ASSISTANT_TOOL_TRACE_TABLE.md](../EVIDENCE_ARCHIVE/INCIDENTS/2026-12-10_ASSISTANT_TOOL_TRACE_TABLE.md)

Blob SHA tại lần đọc: cf91df4e51f524b17be5b6371dfa36afdfd87276 (Git blob SHA-1).

Nguồn ghi:
- Desktop Commander có file history Local tên tool-history.jsonl.
- Có một lần thử get_recent_tool_calls vào ngày 10/12/2026.
- Tool trả nguyên văn: “You've reached this month's Desktop Commander usage, so tool calls are paused.”
- Vì vậy lần gọi lịch sử đó đã không đọc được tool-history.jsonl.

Đây là **một lần gọi bị quota block được ghi nhận trong tài liệu ngày 10/12**, không phải bản thân nội dung tool-history.jsonl; cũng không đủ để kết luận connector vẫn đang bị quota block trong ngày 14/12 nếu chưa có lần kiểm tra mới.

Schema connector hiện diện trong phiên này xác định ba tuyến:
- get_recent_tool_calls: lịch sử Local tool-history.jsonl, tối đa 1.000 lời gọi; output lớn hơn 4 KiB có thể bị lược bỏ; các lời gọi của chính get_recent_tool_calls và track_ui_event không được ghi lại.
- list_remote_tool_calls: danh sách các lời gọi Remote MCP chạy quá thời gian chờ đồng bộ và còn được giữ; không phải danh sách mọi lệnh đồng bộ.
- get_config: cấu hình Desktop Commander, gồm allowed directories, blocked commands, client hiện tại/lịch sử và version.

Ba chức năng này **đã được xác định trong schema**. Trong phiên hiện tại, dữ liệu trả về từ các tuyến Local này chưa được đọc. Không được nhầm “công cụ tồn tại” với “log đã được thu thập”.

## 4. SHA-256 Local đã được ghi trong các Windows readback cũ

Các file JSON dưới đây là readback lịch sử có trong repository. Hash bên dưới là SHA-256 được ghi trong chính receipt; chúng không phải hash của mọi file đã được đọc trong phiên 14/12.

### 4.1. Receipt và source — 24/10/2026

| Thời điểm readback | Vật mang được receipt xác định | SHA-256 | Ghi chú |
|---|---|---|---|
| 19:49:09 +07 | Windows tick receipt WINDOWS_TICK_20261024T124634868138Z.json | feb4cfce54e24d6fdee2fe5b75ba024039b0b4360e1651cbe0bc9e7d6aeb825f | Receipt 450 bytes; exact content readback true. |
| 19:49:09 +07 | windows_SENSON.CSV | 9b25bd723dce06344432597cc4f300053ea5acbf76bdd2ab4f38bf4a1bf34b87 | 35.389.440 bytes; receipt ghi hash được tính lại trực tiếp và khớp. |
| 19:49:09 +07 | telemetry_buffer_sync.py | adb646a0b779374bc636ce8f310eca264b9844d5a0d63078128d17dc357e54a7 | 13.245 bytes; direct source readback/hash. |
| 19:49:09 +07 | BRAID live six-forces receipt | 1fcab3e3a854d3b1a3961acad96cc9342598d2e72c9ce4758d6452b845ac014c | Exact readback true. |
| 19:49:09 +07 | BRAID plural receipt | ceb9dd03186dc6e214693aa5fbb212bcc443b0e5c05ac97c6e1698abf7e2de9d | Exact readback true. |
| 20:09:11 +07 | Windows tick receipt WINDOWS_TICK_20261024T130636999565Z.json | 1127d053f459d011c013a55899810c1a8a16ac3ff21631f2f348e0be753772fd | Exact content readback true. |
| 20:09:11 +07 | HWiNFO Windows CSV | b890b5919089a7a1da32f3f15d6262641b08b1198fb2af939ad9600ab823be6d | 39.922.785 bytes; live sample was not verified. |
| 20:09:11 +07 | BRAID live six-forces receipt | cba158fdb7a3987ee19413cb190024d3ccfc29f207651ef371ead2e3c6b2b045 | Exact readback true. |
| 20:09:11 +07 | BRAID plural receipt | 24b28a7f92dc09bb07e738f3a2d830579c0058bd164770a5df6f786c1a902e14 | Exact readback true. |
| 20:49:35 +07 | Windows tick receipt WINDOWS_TICK_20261024T134143018005Z.json | 9f86d335d8834b42499018de8fd4fb0f08f7946b7724c911dfc84d3c210ee3e3 | Receipt exact readback true. |
| 21:02:56 +07 | Windows tick receipt WINDOWS_TICK_20261024T140136860005Z.json | AD8C0160A5A898A910E28448F9749B58E1B86DB76DC27266A5421E950D53E40C | SHA-256 recomputed directly. |
| 21:17:52 +07 | Windows tick receipt WINDOWS_TICK_20261024T141637185163Z.json | 76ED571E16DCA39B855834A40AECF8296266EFEA994BCEA3FDB457AB19E10C5F | SHA-256 recomputed directly. |
| 23:01:36 +07 | Windows tick receipt WINDOWS_TICK_20261024T160134777515Z.json | b88cf23923daa5359c9f5172a30a4b5a21986a937574f1521e27ea4e32a13ab0 | Exact content readback true. |
| 23:01:36 +07 | Prior tick receipt WINDOWS_TICK_20261024T155634923304Z.json | f5ec310c1bf2bcadb98cda71476ca6ae9e5bde32d9ace022ff7f02f78b893c16 | Historical receipt. |
| 23:01:36 +07 | Prior tick receipt WINDOWS_TICK_20261024T155134381741Z.json | 3391edaf20655313b494383f4de1aaa22579eea9744fc5d135ce79566c2c314d | Historical receipt. |
| 23:01:36 +07 | BRAID six-forces receipt | b9465ab832b31b9244b2109faef680826f6257cfd66d2cdb998e1b3a85eaedf5 | Exact readback true. |
| 23:01:36 +07 | BRAID plural receipt | c50694fb712ff171ede6305a700caadd9ec38d02c839c16cd9174840a0792f16 | Exact readback true. |
| 23:14:01 +07 | Windows tick receipt WINDOWS_TICK_20261024T161134310423Z.json | e755c7ced8483ec16dd9fd2f91d90d3180a5bd39a273d62d24b8ce4c60f04613 | Exact content readback true. |
| 23:14:01 +07 | Prior tick receipt WINDOWS_TICK_20261024T160634195015Z.json | 8ffa1321119e3e5fea630d2d6a6a922045e3e34cd52bb85a64ada09fa9be69fc | Exact content readback true. |
| 23:17:16 +07 | Windows tick receipt WINDOWS_TICK_20261024T161634788294Z.json | 6ea9ddffd86e566ee9de164fb16e6fcbde27b9ec924df8d1eacf93d3bea1427d | Exact content readback true. |
| 23:48:41 +07 | Windows tick receipt WINDOWS_TICK_20261024T164634219800Z.json | 0436d7b164c227d5b1a1da532f8959b21aa7494992f8363ff45d40dcd64d99ca | Exact content readback true. |

Nguồn readback chi tiết:
- [19:49](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T1949ICT.json)
- [20:09](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2009ICT.json)
- [20:40](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2040ICT.json)
- [20:43](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2043ICT.json)
- [21:02](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2102ICT.json)
- [21:17](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2117ICT.json)
- [22:10](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2210ICT.json)
- [23:01](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2301ICT.json)
- [23:14](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2314ICT.json)
- [23:17](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2317ICT.json)
- [23:48](../CURRENT_RUNTIME/WINDOWS_TICK_READBACK_20261024T2348ICT.json)

### 4.2. Các hash khác có trong hồ sơ trước

- Transcript sự kiện Drive ngày 07/10/2026, 6.717 bytes: SHA-256 64ecd570b6fa8ca06b62ebeae3a03148149c0864a93b7b01aa041c32f4e54db0.
- R-000 DOCX source và snapshot, mỗi bản 4.018.343 bytes; được ghi nhận byte-identical: SHA-256 ee73c65c7281b816b5a7885aee67894c6fb33d1301fcd1262532b4ad31c57af1.

Các hash này là hash của artifact cụ thể đã ghi trong lịch sử, không phải hash của toàn bộ file Local đã chạm trong phiên hiện tại.

## 5. Những thao tác Local trước đây được giữ lại trong bản tóm tắt readback

Hồ sơ làm việc trước ghi nhận các vùng/loại dữ liệu sau đã được kiểm tra hoặc đọc:
- W: .codex/session-chat-scan, .codex/history, .codex/sessions;
- các file hội thoại .codex và transcript/archive có liên quan;
- D: archive UBUBU_LOCAL_RAW_ARCHIVE_20261006_EXTRACTED;
- các khu vực PHÒNG CHỈ HUY, BÉ LINH - LIVING MEMORY, ZERO_DAY_GUARD, ZERO_DAY_FORENSICS, G_PREBOOT_BACKUP_20261007_1037 và 00_KHOI_PHUC_3_NGUON_20261008;
- đọc metadata, danh sách thư mục và một số nội dung tệp;
- liệt kê nội dung archive evidence_repo_2026-10-07.tar.gz, đọc transcript sự kiện và ledger;
- đọc các bản sao SQLite Chrome/Edge History theo chế độ read-only, sau đó phân tích URL hội thoại;
- đối chiếu bản R-000 DOCX nguồn với snapshot.

Đây là danh sách vùng và nhóm thao tác được giữ trong bản tóm tắt của phiên trước. **Chưa có raw chronological tool-history đầy đủ với timestamp/arguments/outputs từng call.** Không được biến bản tóm tắt thành log thô.

## 6. Những thao tác GitHub đã thực hiện trong cuộc hội thoại 14/12

Những hành động GitHub dưới đây có kết quả tool trực tiếp trong hội thoại hiện tại:
1. Đọc metadata repository 2708halinh-cloud/SOL-LONG-MACH; xác nhận repository public và quyền kết nối có push.
2. Đọc listing repository, AGENTS.md, CONFIG_SOL/AGENT_MATERIALIZATION_CURRENT.md, CONFIG_SOL/AUTONOMY_INVARIANTS_CURRENT.md, các evidence records và runtime readbacks.
3. Tạo branch incident/2026-12-14-chatgpt-mcp-audit.
4. Tạo hồ sơ chính EVIDENCE/2026-12-14-chatgpt-mcp-authorization-bypass.md, sau đó dịch sang tiếng Việt và đọc lại từ branch.
5. Tạo Pull Request #82; cập nhật title/body tiếng Việt.
6. Tạo phụ lục về tuyến get_recent_tool_calls / list_remote_tool_calls / get_config, đọc lại đúng file.
7. Tìm file paths trong cây GitHub 2.334 entries; không thấy file extension .evtx, .evt, .etl, .blg, .wevt, .sysmon hoặc path rõ ràng mang tên tool-history.jsonl/MCP server audit trong cây được truy vấn.

Các thao tác 1–7 là GitHub provider actions. Chúng không phải Local Windows reads và không thay thế log MCP Local.

## 7. Phần còn thiếu đối với sự cố 14/12

- Nội dung gốc của tool-history.jsonl cho khoảng thời gian sự cố;
- các remote background call records có liên quan (nếu có);
- raw Windows Event Log mà người dùng nói đã ghi lại;
- log hoặc trace tương ứng của MCP server;
- bảng ghép từng tool call với exact path/object, timestamp và read result;
- SHA-256 cho từng file được truy cập trong chính phiên 14/12, hoặc snapshot lịch sử có hash và chain-of-custody đủ để chứng minh bytes ở thời điểm đó.

Các tuyến Local trên có trong connector schema, nhưng chưa được truy xuất trong phiên này. Nguồn dự án yêu cầu xác minh Agent identity và rights trước I/O; phiên hiện tại chưa có materialization record đủ trường gắn với chính phiên. Không tự phong AGENT_ID hoặc TOOL_RIGHTS để vượt qua quy tắc trong chính hồ sơ đang điều tra.

**Kết luận đính chính:** từng có Windows forensic readbacks và SHA-256 Local thật trong lịch sử dự án; người dùng xác nhận có Windows Event Log của sự cố hiện tại; Remote Desktop Commander có tuyến đọc local tool-history. Các dữ kiện đó phải được nêu rõ. Đồng thời, không được giả mạo rằng các artifact gốc của ngày 14/12 đã được phiên này đọc/hash khi chúng chưa được thu về và đối chiếu.

**Trạng thái:** HISTORICAL_WINDOWS_READBACKS_CONFIRMED / HISTORICAL_LOCAL_SHA256_RECEIPTS_CONFIRMED / USER_REPORTS_CURRENT_WINDOWS_EVENT_LOG_EXISTS / CURRENT_SESSION_TOOL_HISTORY_NOT_READ / CURRENT_INCIDENT_PER_FILE_HASH_MANIFEST_NOT_BUILT.
