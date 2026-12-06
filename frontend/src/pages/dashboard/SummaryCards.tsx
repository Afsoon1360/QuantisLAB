import { Card, Col, Row, Statistic, Typography } from 'antd';

import type { DashboardCard } from '../../api/dashboard';
import { formatCount } from '../../utils/format';

const { Text } = Typography;

/**
 * Summary cards. Each card opens the list it was counted from, so a number is never
 * presented without a way to reach its rows (014 FR-002).
 */
export default function SummaryCards({
  cards,
  loading,
  onOpen,
}: {
  cards: DashboardCard[];
  loading: boolean;
  onOpen: (href: string) => void;
}) {
  return (
    <Row gutter={[12, 12]}>
      {cards.map((card) => (
        <Col key={card.key} xs={24} sm={12} lg={8} xl={4}>
          <Card
            hoverable
            loading={loading}
            onClick={() => onOpen(card.href)}
            style={{ height: '100%', cursor: 'pointer' }}
          >
            <Statistic
              title={card.label}
              value={card.value}
              formatter={(value) => formatCount(Number(value))}
              suffix={<span style={{ fontSize: 12 }}>{card.unit}</span>}
            />
            <Text type="secondary" style={{ fontSize: 12 }}>
              {card.note}
            </Text>
          </Card>
        </Col>
      ))}
    </Row>
  );
}
