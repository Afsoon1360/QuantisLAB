import { Card, Col, Empty, Row, Tag, Typography } from 'antd';
import type { SheetSummary } from '../../api/imports';
import { formatCount } from '../../utils/format';

const { Text } = Typography;

const STATUS_LABELS: Record<SheetSummary['status'], string> = {
  populated: 'دارای داده',
  empty: 'خالی',
  missing: 'غایب',
};

const STATUS_COLORS: Record<SheetSummary['status'], string> = {
  populated: 'green',
  empty: 'default',
  missing: 'red',
};

interface Props {
  sheets: SheetSummary[];
}

/** Nine expected sheets with presence, emptiness and raw row count (003 T008, A01). */
export default function SheetStatusCards({ sheets }: Props) {
  if (sheets.length === 0) {
    return <Empty description="گزارش شیت‌ها برای این فایل ثبت نشده است." />;
  }

  return (
    <Row gutter={[12, 12]}>
      {sheets.map((sheet) => (
        <Col key={sheet.name} xs={24} sm={12} md={8} xl={6}>
          <Card size="small" styles={{ body: { padding: 12 } }}>
            <Text dir="ltr" strong style={{ display: 'block', fontSize: 13 }}>
              {sheet.name}
            </Text>
            <div style={{ marginTop: 8, display: 'flex', gap: 8, alignItems: 'center' }}>
              <Tag color={STATUS_COLORS[sheet.status]} style={{ marginInlineEnd: 0 }}>
                {STATUS_LABELS[sheet.status] ?? sheet.status}
              </Tag>
              <Text type="secondary" style={{ fontSize: 12 }}>
                {sheet.status === 'missing' ? 'در فایل نیست' : `${formatCount(sheet.row_count)} ردیف`}
              </Text>
            </div>
          </Card>
        </Col>
      ))}
    </Row>
  );
}
