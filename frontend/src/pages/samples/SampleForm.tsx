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
 * Reception form (024, spec §4.1). The number is issued by the server (007); the form
 * sends the recorded fields and keeps optional ones empty. The bringer needs a name
 * and one contact way (mobile or landline).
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
        bringer_address: values.bringer_address ?? '',
        bringer_landline: values.bringer_landline ?? '',
        bringer_national_id: values.bringer_national_id ?? '',
        sample_type: values.sample_type ?? '',
        quantity: values.quantity || null,
        quantity_unit: values.quantity_unit ?? '',
        container_count: values.container_count || null,
        description: values.description ?? '',
        sample_location: values.sample_location ?? '',
        priority: values.priority ?? 'normal',
        receiver_name: values.receiver_name ?? '',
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
      width={640}
      destroyOnHidden
    >
      <Form form={form} layout="vertical" initialValues={{ origin: 'internal', priority: 'normal' }}>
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

        <Form.Item
          name="bringer_name"
          label={origin === 'external' ? 'نام آورنده (اجباری)' : 'نام آورنده'}
          rules={[{ required: true, message: 'نام آورنده اجباری است.' }]}
        >
          <Input />
        </Form.Item>
        <Form.Item name="bringer_org" label="سازمان آورنده">
          <Input />
        </Form.Item>
        <Form.Item
          name="bringer_phone"
          label="شمارهٔ تماس همراه"
          dependencies={['bringer_landline']}
          rules={[
            ({ getFieldValue }) => ({
              validator(_, value) {
                if (value || (getFieldValue('bringer_landline') ?? '').trim()) {
                  return Promise.resolve();
                }
                return Promise.reject(
                  new Error('دست‌کم یک راه تماس (همراه یا ثابت) لازم است.'),
                );
              },
            }),
          ]}
        >
          <Input dir="ltr" />
        </Form.Item>
        <Form.Item name="bringer_landline" label="تلفن ثابت">
          <Input dir="ltr" />
        </Form.Item>
        <Form.Item name="bringer_address" label="نشانی (اختیاری)">
          <Input />
        </Form.Item>
        <Form.Item name="bringer_national_id" label="کد ملی (اختیاری)">
          <Input dir="ltr" />
        </Form.Item>

        <Form.Item name="sample_type" label="نوع نمونه">
          <Input placeholder="سنگ، خاک، آب، …" />
        </Form.Item>
        <Form.Item name="quantity" label="مقدار نمونه">
          <Input dir="ltr" />
        </Form.Item>
        <Form.Item name="quantity_unit" label="واحد مقدار">
          <Input dir="ltr" placeholder="g، mL، …" />
        </Form.Item>
        <Form.Item name="container_count" label="تعداد ظروف">
          <Input dir="ltr" type="number" min={1} />
        </Form.Item>
        <Form.Item name="description" label="توضیح نمونه">
          <Input.TextArea rows={2} />
        </Form.Item>
        <Form.Item name="sample_location" label="محل برداشت">
          <Input />
        </Form.Item>
        <Form.Item name="priority" label="اولویت">
          <Select
            options={[
              { value: 'normal', label: 'عادی' },
              { value: 'urgent', label: 'فوری' },
            ]}
          />
        </Form.Item>
        <Form.Item name="receiver_name" label="تحویل‌گیرنده">
          <Input />
        </Form.Item>
      </Form>
      {error ? <Alert type="error" showIcon title={error} /> : null}
    </Modal>
  );
}
