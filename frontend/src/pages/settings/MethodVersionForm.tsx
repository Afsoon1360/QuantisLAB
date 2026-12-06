import { useEffect, useState } from 'react';
import { Alert, Button, Divider, Form, Input, Modal, Select, Space, Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';

import {
  ApiError,
  EXECUTION_MODE_LABELS,
  createMethodDraft,
  methodAction,
  patchMethod,
  type ExecutionMode,
  type MethodVersion,
  type MethodWavelength,
} from '../../api/rules';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

const MODE_OPTIONS = (Object.keys(EXECUTION_MODE_LABELS) as ExecutionMode[]).map((mode) => ({
  value: mode,
  label: EXECUTION_MODE_LABELS[mode],
}));

const wavelengthColumns: TableProps<MethodWavelength>['columns'] = [
  { title: 'عنصر', dataIndex: 'element', width: 90, render: (value: string) => <LatinText>{value}</LatinText> },
  {
    title: 'طول‌موج مبنا (nm)',
    dataIndex: 'base_wavelength_nm',
    width: 160,
    render: (value: string) => <LatinText>{value}</LatinText>,
  },
  { title: 'واحد', dataIndex: 'unit', width: 90, render: (value: string) => <LatinText>{value}</LatinText> },
  { title: 'دلیل ثبت', dataIndex: 'reason' },
];

/**
 * Restricted method form (012 FR-002): only the declared fields exist. There is no free
 * formula field, and an approved version is never edited — the caller sends the user to
 * "new draft" instead.
 */
export default function MethodVersionForm({
  open,
  method,
  onClose,
  onSaved,
}: {
  open: boolean;
  method: MethodVersion | null;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [form] = Form.useForm();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [wavelengthForm] = Form.useForm();
  const [addingWavelength, setAddingWavelength] = useState(false);

  const isEdit = Boolean(method);
  const isDraft = method?.status === 'draft';

  useEffect(() => {
    if (!open) {
      return;
    }
    setError(null);
    setHint(null);
    form.setFieldsValue({
      method_code: method?.method_code ?? '',
      method_name: method?.method_name ?? '',
      execution_mode: method?.execution_mode ?? 'off',
      valid_from: method?.valid_from ?? '',
      valid_to: method?.valid_to ?? '',
      is_hypothetical: method?.is_hypothetical ?? false,
      note: method?.note ?? '',
    });
  }, [form, method, open]);

  const submit = async (values: Record<string, unknown>) => {
    setSaving(true);
    setError(null);
    setHint(null);
    try {
      if (!isEdit) {
        await createMethodDraft(values);
      } else if (method) {
        await patchMethod(method.id, {
          method_name: values.method_name,
          execution_mode: values.execution_mode,
          valid_from: values.valid_from || null,
          valid_to: values.valid_to || null,
          note: values.note,
        });
      }
      onSaved();
      onClose();
    } catch (caught) {
      if (caught instanceof ApiError && caught.code === 'version_locked') {
        setError(caught.message);
        setHint(
          typeof caught.payload.hint === 'string'
            ? caught.payload.hint
            : 'از دکمهٔ «ساخت نسخهٔ جدید» استفاده کنید.',
        );
      } else {
        setError(caught instanceof ApiError ? caught.message : 'ذخیره انجام نشد.');
      }
    } finally {
      setSaving(false);
    }
  };

  const addWavelength = async (values: Record<string, string>) => {
    if (!method) {
      return;
    }
    setAddingWavelength(true);
    setError(null);
    try {
      await methodAction(method.id, 'wavelengths', values);
      wavelengthForm.resetFields();
      onSaved();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت طول‌موج انجام نشد.');
    } finally {
      setAddingWavelength(false);
    }
  };

  return (
    <Modal
      open={open}
      width={900}
      title={isEdit ? `ویرایش پیش‌نویس روش ${method?.method_code ?? ''}` : 'ثبت نسخهٔ جدید روش'}
      okText={isEdit ? 'ذخیرهٔ پیش‌نویس' : 'ثبت پیش‌نویس'}
      cancelText="انصراف"
      confirmLoading={saving}
      onOk={() => form.submit()}
      onCancel={onClose}
      destroyOnHidden
    >
      <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
        <Alert
          type="info"
          showIcon
          title="هیچ مقدار علمی پیش‌فرضی در این فرم نیست."
          description="حد، واحد و طول‌موج فقط از ورودی شما ثبت می‌شود. نسخهٔ مصوب با این فرم تغییر نمی‌کند؛ برای تغییر، نسخهٔ جدید پیش‌نویس بسازید."
        />

        <Form form={form} layout="vertical" onFinish={(values) => void submit(values)}>
          <Form.Item
            name="method_code"
            label="کد روش"
            rules={isEdit ? [] : [{ required: true, message: 'کد روش اجباری است.' }]}
          >
            <Input dir="ltr" disabled={isEdit} placeholder="ICP-OES-1" />
          </Form.Item>
          <Form.Item name="method_name" label="نام روش">
            <Input />
          </Form.Item>
          <Form.Item name="execution_mode" label="حالت اجرا">
            <Select options={MODE_OPTIONS} />
          </Form.Item>
          <Space wrap>
            <Form.Item name="valid_from" label="معتبر از">
              <Input type="date" dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="valid_to" label="معتبر تا">
              <Input type="date" dir="ltr" style={{ width: 180 }} />
            </Form.Item>
          </Space>
          <Form.Item name="note" label="یادداشت">
            <Input.TextArea rows={2} maxLength={500} />
          </Form.Item>
        </Form>

        {error && <Alert type="error" showIcon title={error} />}
        {hint && <Alert type="info" showIcon title={`مسیر پیشنهادی: ${hint}`} />}

        {isEdit && (
          <>
            <Divider>طول‌موج‌های مبنا</Divider>
            {!isDraft && (
              <Alert
                type="warning"
                showIcon
                title="این نسخه مصوب/منسوخ است و طول‌موج آن تغییر نمی‌کند."
                description="برای تغییر، از دکمهٔ «ساخت نسخهٔ جدید» استفاده کنید."
              />
            )}
            <Table<MethodWavelength>
              size="small"
              bordered
              rowKey="element"
              columns={wavelengthColumns}
              dataSource={method?.wavelengths ?? []}
              pagination={false}
              locale={{ emptyText: 'هیچ طول‌موجی ثبت نشده است.' }}
            />
            {isDraft && (
              <Form
                form={wavelengthForm}
                layout="inline"
                onFinish={(values) => void addWavelength(values as Record<string, string>)}
              >
                <Form.Item name="element" rules={[{ required: true, message: 'عنصر؟' }]}>
                  <Input placeholder="عنصر" style={{ width: 90 }} />
                </Form.Item>
                <Form.Item name="wavelength_nm" rules={[{ required: true, message: 'طول‌موج؟' }]}>
                  <Input placeholder="324.754" dir="ltr" style={{ width: 130 }} />
                </Form.Item>
                <Form.Item name="unit" rules={[{ required: true, message: 'واحد؟' }]}>
                  <Input placeholder="nm" dir="ltr" style={{ width: 90 }} />
                </Form.Item>
                <Form.Item name="reason">
                  <Input placeholder="دلیل ثبت" style={{ width: 220 }} />
                </Form.Item>
                <Form.Item>
                  <Button htmlType="submit" loading={addingWavelength}>
                    ثبت طول‌موج
                  </Button>
                </Form.Item>
              </Form>
            )}
          </>
        )}

        <Text type="secondary">
          طول‌موج و حد هیچ‌جا حدس زده نمی‌شود؛ اگر برای عنصری ثبت نشده باشد، ارزیابی آن عنصر انجام
          نمی‌شود.
        </Text>
        <Tag color="default">فرم محدود — بدون فیلد فرمول آزاد</Tag>
      </Space>
    </Modal>
  );
}
