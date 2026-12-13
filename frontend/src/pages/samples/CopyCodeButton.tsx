import { useState } from 'react';
import { Button, message } from 'antd';
import { CopyOutlined } from '@ant-design/icons';

interface Props {
  code: string;
  size?: 'small' | 'middle';
}

/**
 * One-click copy of the acceptance code (018 FR-004). Clipboard access can be refused
 * by the browser; the callback then says so instead of pretending it worked.
 */
export default function CopyCodeButton({ code, size = 'small' }: Props) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      message.success('کد پذیرش کپی شد.');
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      message.warning('مرورگر اجازهٔ کپی نداد؛ کد را دستی انتخاب کنید.');
    }
  };

  return (
    <Button
      size={size}
      type="text"
      icon={<CopyOutlined />}
      onClick={() => void copy()}
      aria-label={`کپی کد ${code}`}
    >
      {copied ? 'کپی شد' : 'کپی'}
    </Button>
  );
}
