import { useNavigate } from 'react-router-dom';
import { Card, Col, Empty, List, Row, Space, Tag, Typography } from 'antd';

import type { PendingQueue } from '../../api/dashboard';
import { formatCount } from '../../utils/format';

const { Text, Title } = Typography;

/**
 * Action queue (014 FR-008). Counts come from the same endpoint as the summary, so
 * the card and the list it opens always agree.
 */
export default function PendingQueue({ queues }: { queues: PendingQueue[] }) {
  const navigate = useNavigate();

  return (
    <div>
      <Title level={5} style={{ marginBottom: 4 }}>
        موارد منتظر اقدام
      </Title>
      <Text type="secondary" style={{ fontSize: 12 }}>
        هر مورد فقط وضعیت ثبت‌شده را نشان می‌دهد؛ هیچ تصمیم علمی در این صفحه گرفته نمی‌شود.
      </Text>

      <Row gutter={[12, 12]} style={{ marginTop: 12 }}>
        {queues.map((queue) => (
          <Col key={queue.key} xs={24} lg={8}>
            <Card
              size="small"
              title={
                <Space>
                  <span>{queue.label}</span>
                  <Tag color={queue.count > 0 ? 'orange' : 'default'}>
                    {formatCount(queue.count)}
                  </Tag>
                </Space>
              }
              extra={
                <a onClick={() => navigate(queue.href)} role="button">
                  فهرست کامل
                </a>
              }
              style={{ height: '100%' }}
            >
              {queue.items.length === 0 ? (
                <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="موردی نیست." />
              ) : (
                <List
                  size="small"
                  dataSource={queue.items}
                  renderItem={(item) => (
                    <List.Item
                      actions={[
                        <a key="open" onClick={() => navigate(item.href)} role="button">
                          باز کردن
                        </a>,
                      ]}
                    >
                      <List.Item.Meta
                        title={item.title}
                        description={
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            {item.subtitle} — {item.meta}
                          </Text>
                        }
                      />
                    </List.Item>
                  )}
                />
              )}
              {queue.truncated ? (
                <Text type="secondary" style={{ fontSize: 12 }}>
                  فقط {formatCount(queue.items.length)} مورد نخست از {formatCount(queue.count)} مورد
                  نمایش داده می‌شود.
                </Text>
              ) : null}
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
