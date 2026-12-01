import { Empty, Space, Tag, Timeline, Typography } from 'antd';
import type { StatusTransition } from '../../api/imports';
import { formatDateTime } from '../../utils/format';

const { Text } = Typography;

interface Props {
  transitions: StatusTransition[];
}

/**
 * The recorded status chain with its actor, time and reason (003 FR-005).
 * Anything beyond the four known states is shown verbatim instead of being hidden.
 */
export default function FileStatusTimeline({ transitions }: Props) {
  if (transitions.length === 0) {
    return <Empty description="گذار وضعیتی برای این فایل ثبت نشده است." />;
  }

  return (
    <Timeline
      items={transitions.map((item) => ({
        color: item.to_status === 'PARSE_FAILED' ? 'red' : 'blue',
        content: (
          <Space orientation="vertical" size={2}>
            <Text strong>
              {item.from_label} ← {item.to_label}
            </Text>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {formatDateTime(item.at)}
              {item.actor ? ` — کاربر: ${item.actor}` : ' — بدون کاربر ثبت‌شده'}
            </Text>
            <Tag style={{ width: 'fit-content' }} dir="ltr">
              {item.reason || 'بدون علت ثبت‌شده'}
            </Tag>
          </Space>
        ),
      }))}
    />
  );
}
