import { Alert, Button, Space, Typography } from 'antd';
import { CheckCircleOutlined } from '@ant-design/icons';

const { Text } = Typography;

/**
 * Bulk approval bar (013 US4).
 *
 * The server re-checks every id and refuses rows that still have an open warning, so
 * the bar never decides the verdict itself.
 */
export default function BulkApproveBar({
  count,
  busy,
  onApprove,
}: {
  count: number;
  busy: boolean;
  onApprove: () => void;
}) {
  return (
    <Alert
      type="info"
      showIcon
      message={
        <Space size="middle" wrap>
          <Text>{count > 0 ? `${count} ردیف انتخاب شده است.` : 'برای تأیید گروهی، ردیف‌ها را انتخاب کنید.'}</Text>
          <Button
            type="primary"
            icon={<CheckCircleOutlined />}
            disabled={count === 0}
            loading={busy}
            onClick={onApprove}
          >
            تأیید گروهی
          </Button>
          <Text type="secondary">
            ردیف‌های دارای هشدار باز یا QC غیرقبول در تأیید گروهی شرکت نمی‌کنند.
          </Text>
        </Space>
      }
    />
  );
}
