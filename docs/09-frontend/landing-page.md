# Landing page

Trang công khai tại `/`, phong cách tối giản như elevenlabs.io: nền sáng ấm theo token của app, tiêu đề lớn font nhẹ, nút pill, mockup dựng bằng CSS.

## Định tuyến

| Đường dẫn | Nội dung |
|---|---|
| `/` | Landing (route group `(marketing)`), người đã đăng nhập được chuyển sang `/meetings` bởi `SignedInRedirect` |
| `/meetings` | Dashboard bản ghi (trước đây ở `/`), file `src/app/(app)/meetings/page.tsx` |

File đã đổi ngoài code landing:

- `src/app/(app)/page.tsx` chuyển thành `src/app/(app)/meetings/page.tsx`.
- `src/components/layout/navigation.ts`: mục "Bản Ghi & Dự Án" trỏ `/meetings`.
- `src/components/layout/BrandLink.tsx`: logo trỏ `/meetings` khi đã đăng nhập, `/` khi chưa.
- `src/components/meeting/MeetingHeader.tsx`, `src/app/(app)/meetings/[id]/page.tsx`: nút quay lại trỏ `/meetings`.
- `src/lib/auth-redirect.ts`: thêm `HOME_PATH = "/meetings"`, là đích mặc định sau đăng nhập (kể cả khi `next=/`); cập nhật `tests/auth-redirect.test.ts`.
- `tailwind.config.ts`: thêm keyframes `wave`, `fade-up`, `drift`, `caret`.
- `eslint.config.mjs`: bỏ qua mọi thư mục `.next*/` (các thư mục build phụ của dev server).

## Trang đăng nhập, đăng ký và liên kết giữa các trang

- `(auth)/layout.tsx` dựng khung hai cột: `AuthSidePanel` (nền tối, sóng âm, lợi ích chính; ẩn dưới `lg`) và cột form với `AuthTopBar` (logo trên di động, liên kết "Trang chủ", "Bảng giá"). Login, register, forgot-password dùng chung khung qua `AuthFormShell`.
- `AuthRedirect` chuyển người đã đăng nhập khỏi các trang auth tới `safeNextPath(next)`; bỏ qua các trang `/auth/*` (callback OAuth tự điều hướng).
- `/pricing` là trang bảng giá độc lập (cùng layout marketing), mở được cho cả khách và người đã đăng nhập; nút gói trỏ `/register` hoặc `/meetings` nếu đã đăng nhập.
- Header landing: mục điều hướng dùng đường dẫn đầy đủ (`/#features`, `/pricing`) nên hoạt động từ mọi trang marketing; người đã đăng nhập thấy "Vào ứng dụng".
- Luồng: landing, pricing <-> login <-> register <-> forgot-password; từ mọi trang auth quay về `/` hoặc `/pricing`; sau đăng nhập tới `next` hoặc `/meetings`.

## Cấu trúc

- `src/app/(marketing)/layout.tsx`: header, footer, cỡ chữ nền 14px (điện thoại) và 16px từ `sm`.
- `src/app/(marketing)/page.tsx`: ghép các section, khai báo metadata.
- `src/components/landing/`: `LandingHeader` (client, menu di động), `Hero`, `ProductMockup`, `WaveBars`, `FeatureSection`, `HowItWorks`, `PricingSection` (client), `FaqSection` (thẻ `details`, không cần JS), `CtaBanner`, `LandingFooter`, `SignedInRedirect`, `landing-content.ts` (nội dung tĩnh).
- `src/lib/landing-plans.ts`: `resolveLandingPlans` và `formatLandingPrice`; có test ở `tests/landing-plans.test.ts`.

## Bảng giá

`PricingSection` dùng `usePlans` gọi `GET /api/v1/plans` (công khai). Khi đang tải hoặc lỗi (ví dụ CORS, backend tắt) dùng `FALLBACK_PLANS` trùng seed của backend. Danh sách tính năng sinh bằng `describePlanFeatures`, nên khớp với `plan-display` trong app. Mọi nút dẫn tới `/register`.

## Responsive và chuyển động

- Điện thoại: body 14px, hero h1 28px, mockup rút gọn (ẩn một lượt thoại, ẩn tổng thời lượng); từ `sm` chữ lớn dần, h1 48px, từ `lg` 64px.
- Điều hướng ngang hiện từ `lg`; dưới đó là menu thả xuống (đóng bằng Escape hoặc khi chọn mục).
- Thanh sóng âm, caret, nền trôi và hiệu ứng vào trang đều dùng `motion-safe:`; người dùng bật reduced motion sẽ thấy bản tĩnh.
- Mockup và các hình minh họa trong thẻ tính năng đặt `aria-hidden`.

## Kiểm tra

`pnpm lint`, `pnpm typecheck`, `pnpm test` đều pass. Đã xem bằng trình duyệt ở 375px, 768px, 1440px: không tràn ngang, menu di động, bảng giá fallback và chuyển hướng người đã đăng nhập từ `/` sang `/meetings` hoạt động.

Lưu ý khi chạy thử cục bộ: dev server chỉ hydrate trên `localhost` hoặc `*.localhost`; mở bằng `127.0.0.1` sẽ không chạy JS. Một origin khác `localhost` (ví dụ `app.localhost`) bị CORS chặn khi gọi `/plans`, lúc đó bảng giá dùng dữ liệu fallback.
