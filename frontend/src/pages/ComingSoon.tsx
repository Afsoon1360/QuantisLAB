import { Card, Typography } from 'antd';

const { Paragraph, Title } = Typography;

/**
 * Placeholder for a menu section whose content belongs to a later plan. It is reachable
 * only through the capability gate, so the menu item and the route stay honest.
 */
export default function ComingSoon({ title, plan }: { title: string; plan: string }) {
  return (
    <Card>
      <Title level={4} style={{ marginTop: 0 }}>
        {title}
      </Title>
      <Paragraph>
        این بخش در پلن <span dir="ltr">{plan}</span> ساخته می‌شود. تا آن زمان هیچ داده‌ای در آن
        نمایش داده نمی‌شود و هیچ محاسبه‌ای انجام نمی‌گیرد.
      </Paragraph>
    </Card>
  );
}
