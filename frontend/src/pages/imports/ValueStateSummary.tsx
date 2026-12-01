import { Col, Row, Space, Statistic, Tag, Typography } from 'antd';
import type { ValueState } from '../../api/imports';
import { formatCount } from '../../utils/format';

const { Text } = Typography;

export const STATE_LABELS: Record<ValueState, string> = {
  numeric: 'عددی',
  zero: 'صفر',
  negative: 'منفی',
  text: 'متن',
  empty: 'خالی',
  less_than: 'کمتر از حد',
  greater_than: 'بیشتر از حد',
  parse_error: 'خطای خواندن',
};

export const STATE_COLORS: Record<ValueState, string> = {
  numeric: 'default',
  zero: 'default',
  negative: 'orange',
  text: 'blue',
  empty: 'default',
  less_than: 'purple',
  greater_than: 'purple',
  parse_error: 'red',
};

const STATE_ORDER: ValueState[] = [
  'numeric',
  'zero',
  'negative',
  'text',
  'empty',
  'less_than',
  'greater_than',
  'parse_error',
];

interface Props {
  counts: Record<string, number>;
  elementCounts: Record<string, number>;
  readingCount: number;
  valueCount: number;
}

/**
 * Distribution of the semantic value states and of the elements (003 FR-002).
 * Every count is a count of raw cells; `<`, `>`, text, empty and negative keep their own
 * state and are never folded into a number.
 */
export default function ValueStateSummary({
  counts,
  elementCounts,
  readingCount,
  valueCount,
}: Props) {
  return (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      <Row gutter={[12, 12]}>
        <Col xs={12} sm={8} md={6}>
          <Statistic title="ردیف‌های قرائت" value={readingCount} formatter={(v) => formatCount(Number(v))} />
        </Col>
        <Col xs={12} sm={8} md={6}>
          <Statistic title="مقدارهای خوانده‌شده" value={valueCount} formatter={(v) => formatCount(Number(v))} />
        </Col>
        <Col xs={12} sm={8} md={6}>
          <Statistic
            title="عناصر شناسایی‌شده"
            value={Object.keys(elementCounts).length}
            formatter={(v) => formatCount(Number(v))}
          />
        </Col>
        <Col xs={12} sm={8} md={6}>
          <Statistic
            title="وضعیت‌های دارای شمارش"
            value={STATE_ORDER.filter((state) => (counts[state] ?? 0) > 0).length}
            formatter={(v) => formatCount(Number(v))}
          />
        </Col>
      </Row>

      <Space wrap size={[8, 8]}>
        {STATE_ORDER.map((state) => (
          <Tag key={state} color={STATE_COLORS[state]} style={{ paddingBlock: 2 }}>
            {STATE_LABELS[state]}: <strong dir="ltr">{formatCount(counts[state] ?? 0)}</strong>
          </Tag>
        ))}
      </Space>

      <div>
        <Text type="secondary">توزیع شمارش مقدارها بر اساس عنصر:</Text>
        <div style={{ marginTop: 8 }}>
          <Space wrap size={[8, 8]}>
            {Object.entries(elementCounts).map(([element, count]) => (
              <Tag key={element} style={{ paddingBlock: 2 }}>
                <Text dir="ltr">{element}</Text>: <strong dir="ltr">{formatCount(count)}</strong>
              </Tag>
            ))}
          </Space>
        </div>
      </div>
    </Space>
  );
}
