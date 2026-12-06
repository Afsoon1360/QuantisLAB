import { useEffect } from 'react';
import { Alert, Form, Input, Modal, Typography } from 'antd';

import type { RunResultRow } from '../../api/results';

const { Text } = Typography;

export interface ChangeFormValues {
  value: string;
  unit: string;
  reason: string;
}

/**
 * Manual change form (013 US3).
 *
 * The reason is required both here and on the server (A19); the raw value is shown
 * read-only because no UI path may modify it.
 */
export default function ChangeValueModal({
  row,
  busy,
  error,
  onCancel,
  onSubmit,
}: {
  row: RunResultRow | null;
  busy: boolean;
  error: string | null;
  onCancel: () => void;
  onSubmit: (values: ChangeFormValues) => void;
}) {
  const [form] = Form.useForm<ChangeFormValues>();

  useEffect(() => {
    if (row) {
      form.setFieldsValue({
        value: row.official_value ?? '',
        unit: row.unit,
        reason: '',
      });
    }
  }, [form, row]);

  return (
    <Modal
      title={row ? `تغییر مقدار ${row.element} / ${row.sample_id}` : 'تغییر مقدار'}
      open={row !== null}
      onCancel={onCancel}
      okText="ثبت نسخهٔ جدید"
      cancelText="انصراف"
      confirmLoading={busy}
      onOk={() => void form.submit()}
      destroyOnHidden
    >
      {row ? (
        <>
          <Alert
            type="warning"
            showIcon
            style={{ marginBottom: 12 }}
            message="تغییر، نسخهٔ جدید می‌سازد و به تأیید تازه نیاز دارد."
            description="مقدار خام خوانده‌شده از فایل تغییر نمی‌کند؛ فقط مقدار بازبینی‌شده ثبت می‌شود."
          />
          <dl style={{ marginBottom: 12 }}>
            <dt>
              <Text type="secondary">مقدار خام</Text>
            </dt>
            <dd dir="ltr" style={{ margin: 0 }}>
              {row.raw_text || '—'} {row.unit}
            </dd>
            <dt>
              <Text type="secondary">مقدار رسمی فعلی</Text>
            </dt>
            <dd dir="ltr" style={{ margin: 0 }}>
              {row.official_value ?? '—'} {row.unit}
            </dd>
          </dl>
          <Form form={form} layout="vertical" onFinish={onSubmit} requiredMark>
            <Form.Item
              label="مقدار بازبینی‌شده"
              name="value"
              rules={[{ required: true, message: 'مقدار را وارد کنید.' }]}
            >
              <Input dir="ltr" inputMode="decimal" />
            </Form.Item>
            <Form.Item label="واحد" name="unit" rules={[{ required: true, message: 'واحد را وارد کنید.' }]}>
              <Input dir="ltr" />
            </Form.Item>
            <Form.Item
              label="دلیل تغییر (اجباری)"
              name="reason"
              rules={[{ required: true, whitespace: true, message: 'دلیل تغییر اجباری است.' }]}
            >
              <Input.TextArea rows={3} maxLength={500} showCount />
            </Form.Item>
          </Form>
          {error ? <Alert type="error" showIcon message={error} /> : null}
        </>
      ) : null}
    </Modal>
  );
}
