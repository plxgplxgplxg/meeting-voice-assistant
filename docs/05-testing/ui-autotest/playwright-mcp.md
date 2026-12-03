# Playwright MCP cho UI autotest

Repo đã có cấu hình MCP theo workspace tại [`.codex/config.toml`](../../../.codex/config.toml). Codex khởi chạy Playwright MCP qua `npx` khi cần dùng; không thêm package vào ứng dụng.

## Cấu hình

- Browser chạy headless với hồ sơ tạm, không dùng lại phiên đăng nhập cá nhân.
- Bật nhóm công cụ `testing`, `network` và `storage` để xác minh UI, chặn request và quản lý trạng thái phiên.
- Ảnh chụp và tệp đầu ra tự sinh được lưu trong `.playwright-mcp/`, đã loại khỏi Git.
- MCP dùng `@playwright/mcp@latest`; lần đầu khởi chạy cần kết nối mạng để tải package.

Sau khi thêm hoặc sửa cấu hình MCP của workspace, khởi động lại hoặc reload Codex để nạp server. Nếu Codex hỏi tin cậy workspace, hãy chấp nhận để cấu hình `.codex/config.toml` có hiệu lực. Có thể kiểm tra server đã đăng ký bằng `codex mcp list`.

Nếu browser Chromium chưa có trên máy, cài bằng:

```bash
npx --yes @playwright/mcp@latest install-browser chromium
```

## Chạy bộ UI autotest

Khởi động ứng dụng và tạo fixture theo [runbook](ui-autotest-runbook.md):

```bash
scripts/dev-local.sh up
.venv/bin/python scripts/ui_autotest_seed.py
```

Sau đó dùng Playwright MCP để chạy từng nhóm trong `run/` theo thứ tự ở runbook. Ưu tiên accessibility snapshot và nhãn UI; chụp ảnh khi một ca thất bại. Ghi kết quả theo định dạng `results.csv` được mô tả trong runbook.

## Cấu hình MCP tương đương

Nếu dùng MCP client khác, cấu hình stdio server như sau:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "npx",
      "args": [
        "--yes",
        "@playwright/mcp@latest",
        "--headless",
        "--isolated",
        "--caps=testing,network,storage",
        "--output-dir=.playwright-mcp"
      ]
    }
  }
}
```
