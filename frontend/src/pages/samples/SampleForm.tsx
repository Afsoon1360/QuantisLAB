import { useEffect, useState } from 'react';
import { Alert, Form, Input, Modal, Radio, Select } from 'antd';

import {
  ApiError,
  createSample,
  fetchProjects,
  type ProjectEntry,
  type SampleEntry,
} from '../../api/samples';

interface Props {
  open: boolean;
  onClose: () => void;
  onCreated: (sample: SampleEntry) => void;
}

/**
 * Reception form of 017. The number is issued by the server (007); the form only sends
 * the choices, and an external sample always needs the bringer name.
 */
export default function SampleForm({ open, onClose, onCreated }: Props) {
  const [form] = Form.useForm();
  const [projects, setProjects] = useState<ProjectEntry[]>([]);
  const [origin, setOrigin] = useState<'internal' | 'external'>('internal');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return;
    }
    void fetchProjects()
      .then((data) => setProjects(data.projects))
      .catch(() => setProjects([]));
  }, [open]);

  const submit = async () => {
    setError(null);
    const values = await form.validateFields();
    setBusy(true);
    try {
      const created = await createSample({
        project: values.project,
        origin: values.origin,
        client_reference: values.client_reference ?? '',
        bringer_name: values.bringer_name ?? '',
        bringer_org: values.bringer_org ?? '',
        bringer_phone: values.bringer_phone ?? '',
      });
      form.resetFields();
      setOrigin('internal');
      onCreated(created);
      onClose();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت نمونه انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      open={open}
      title="پذیرش نمونهٔ تازه"
      okText="ثبت نمونه"
      cancelText="انصراف"
      confirmLoading={busy}
      onOk={() => void submit()}
      onCancel={onClose}
      destroyOnHidden
    >
      <Form form={form} layout="vertical" initialValues={{ origin: 'internal' }}>
        <Form.Item
          name="project"
          label="پروژه"
          rules={[{ required: true, message: 'پروژه را انتخاب کنید.' }]}
        >
          <Select
            placeholder="پروژه"
            options={projects.map((item) => ({
              value: item.id,
              label: `${item.code} — ${item.name}`,
            }))}
            notFoundContent="پروژه‌ای ثبت نشده است."
          />
        </Form.Item>
        <Form.Item name="origin" label="منشأ نمونه" rules={[{ required: true }]}>
          <Radio.Group
            onChange={(event) => setOrigin(event.target.value as 'internal' | 'external')}
            options={[
              { value: 'internal', label: 'داخلی' },
              { value: 'external', label: 'خارجی' },
            ]}
          />
        </Form.Item>
        <Form.Item name="client_reference" label="شناسه یا کد مشتری">
          <Input dir="ltr" placeholder="خالی = بدون شناسه" />
        </Form.Item>
        {origin === 'external' ? (
          <>
            <Form.Item
              name="bringer_name"
              label="نام آورنده"
              rules={[{ required: true, message: 'برای نمونهٔ خارجی نام آورنده اجباری است.' }]}
            >
              <Input />
            </Form.Item>
            <Form.Item name="bringer_org" label="سازمان آورنده">
              <Input />
            </Form.Item>
            <Form.Item name="bringer_phone" label="شمارهٔ تماس">
              <Input dir="ltr" />
            </Form.Item>
          </>
        ) : null}
      </Form>
      {error ? <Alert type="error" showIcon title={error} /> : null}
    </Modal>
  );
}
