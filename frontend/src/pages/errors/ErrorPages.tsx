import { Button, Result, Space } from 'antd';
import { Link } from 'react-router-dom';

/**
 * Persian error states (011 FR-007). They name the situation in plain words and never
 * show a stack trace, an exception name or a server code.
 */

export function UnauthorizedPage() {
  return (
    <Result
      status="warning"
      title="نشست شما معتبر نیست"
      subTitle="برای ادامه دوباره وارد شوید. مسیر فعلی پس از ورود حفظ می‌شود."
      extra={
        <Link to="/login">
          <Button type="primary">رفتن به صفحهٔ ورود</Button>
        </Link>
      }
    />
  );
}

export function ForbiddenPage() {
  return (
    <Result
      status="403"
      title="دسترسی به این بخش مجاز نیست"
      subTitle="این صفحه برای نقش شما در دسترس نیست. در صورت نیاز با مدیر سامانه تماس بگیرید."
      extra={
        <Space>
          <Link to="/imports">
            <Button type="primary">بازگشت به ورودی‌ها</Button>
          </Link>
        </Space>
      }
    />
  );
}

export function NotFoundPage() {
  return (
    <Result
      status="404"
      title="این صفحه پیدا نشد"
      subTitle="نشانی واردشده در سامانه وجود ندارد یا جابه‌جا شده است."
      extra={
        <Link to="/imports">
          <Button type="primary">بازگشت به ورودی‌ها</Button>
        </Link>
      }
    />
  );
}

export function ServerErrorPage() {
  return (
    <Result
      status="500"
      title="خطایی در سرور رخ داد"
      subTitle="درخواست شما انجام نشد. لطفاً دوباره تلاش کنید؛ اگر تکرار شد با مدیر سامانه تماس بگیرید."
      extra={
        <Button type="primary" onClick={() => window.location.reload()}>
          تلاش دوباره
        </Button>
      }
    />
  );
}
