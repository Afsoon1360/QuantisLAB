import { useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Descriptions,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Switch,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  addReferenceValue,
  createReferenceMaterial,
  isExpired,
  type ReferenceMaterialEntry,
  type ReferenceValueEntry,
} from '../../api/rules';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

const valueColumns: TableProps<ReferenceValueEntry>['columns'] = [
  { title: 'عنصر', dataIndex: 'element', width: 100, render: (v: string) => <LatinText>{v}</LatinText> },
  {
    title: 'مقدار گواهی‌شده',
    dataIndex: 'certified_value',
    width: 170,
    render: (v: string) => <LatinText>{v}</LatinText>,
  },
  { title: 'واحد', dataIndex: 'unit', width: 100, render: (v: string) => <LatinText>{v}</LatinText> },
  {
    title: 'عدم قطعیت',
    dataIndex: 'uncertainty',
    width: 130,
    render: (v: string | null) => <LatinText>{v ?? '—'}</LatinText>,
  },
];

/**
 * Reference materials (012 US4). A missing element value stays "unknown": the page never
 * shows zero for it and never offers an expired material as usable.
 */
export default function ReferenceMaterialPage({
  materials,
  canManage,
  loading,
  onReload,
}: {
  materials: ReferenceMaterialEntry[];
  canManage: boolean;
  loading: boolean;
  onReload: () => void;
}) {
  const [createOpen, setCreateOpen] = useState(false);
  const [valueTarget, setValueTarget] = useState<ReferenceMaterialEntry | null>(null);
  const [checkTarget, setCheckTarget] = useState<ReferenceMaterialEntry | null>(null);
  const [checkedElement, setCheckedElement] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createForm] = Form.useForm();
  const [valueForm] = Form.useForm();

  const checkedValue = useMemo(() => {
    if (!checkTarget || !checkedElement.trim()) {
      return null;
    }
    return (
      checkTarget.values.find(
        (row) => row.element.toLowerCase() === checkedElement.trim().toLowerCase(),
      ) ?? null
    );
  }, [checkTarget, checkedElement]);

  const submitCreate = async (values: Record<string, unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await createReferenceMaterial({
        ...values,
        valid_from: values.valid_from || null,
        valid_to: values.valid_to || null,
      });
      message.success('مادهٔ مرجع ثبت شد.');
      createForm.resetFields();
      setCreateOpen(false);
      onReload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت مادهٔ مرجع انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const submitValue = async (values: Record<string, unknown>) => {
    if (!valueTarget) {
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await addReferenceValue(valueTarget.id, values);
      message.success('مقدار عنصر ثبت شد.');
      valueForm.resetFields();
      setValueTarget(null);
      onReload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت مقدار انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const columns: TableProps<ReferenceMaterialEntry>['columns'] = [
    {
      title: 'کد',
      dataIndex: 'code',
      width: 160,
      render: (value: string) => <LatinText>{value}</LatinText>,
    },
    { title: 'نام', dataIndex: 'name', width: 220 },
    {
      title: 'نوع',
      dataIndex: 'kind',
      width: 100,
      render: (value: string) =>
        value ? <LatinText>{value.toUpperCase()}</LatinText> : <Text type="secondary">نامشخص</Text>,
    },
    {
      title: 'بچ',
      dataIndex: 'batch',
      width: 120,
      render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
    },
    {
      title: 'شمارهٔ گواهی',
      dataIndex: 'certificate_ref',
      width: 160,
      render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
    },
    {
      title: 'ماتریس',
      dataIndex: 'matrix',
      width: 120,
      render: (value: string) => (value ? <LatinText>{value}</LatinText> : '—'),
    },
    {
      title: 'وضعیت',
      width: 130,
      render: (_, row) => (
        <Space size={4} wrap>
          {row.is_certified ? <Tag color="blue">گواهی‌شده</Tag> : <Tag>بدون گواهی</Tag>}
          {isExpired(row) && <Tag color="red">منقضی</Tag>}
        </Space>
      ),
    },
    {
      title: 'اعتبار',
      width: 200,
      render: (_, row) => (
        <Text>
          <LatinText>{row.valid_from ?? '—'}</LatinText> تا <LatinText>{row.valid_to ?? '—'}</LatinText>
        </Text>
      ),
    },
    {
      title: 'مقادیر ثبت‌شده',
      width: 140,
      render: (_, row) => <Text dir="ltr">{row.values.length}</Text>,
    },
    {
      title: 'عملیات',
      width: 230,
      render: (_, row) => (
        <Space wrap size={4}>
          <Button size="small" onClick={() => setCheckTarget(row)}>
            بررسی مقدار عنصر
          </Button>
          {canManage && (
            <Button
              size="small"
              type="primary"
              disabled={isExpired(row)}
              title={isExpired(row) ? 'مادهٔ منقضی قابل ویرایش نیست.' : undefined}
              onClick={() => setValueTarget(row)}
            >
              ثبت مقدار
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      <Space style={{ justifyContent: 'space-between', width: '100%' }} wrap>
        <Text type="secondary">
          عنصری که مقدار گواهی‌شده ندارد «نامشخص» است، نه صفر؛ ارزیابی آن عنصر انجام نمی‌شود.
        </Text>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={onReload} loading={loading}>
            تازه‌سازی
          </Button>
          {canManage && (
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>
              ثبت مادهٔ مرجع
            </Button>
          )}
        </Space>
      </Space>

      {error && <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />}

      <Table<ReferenceMaterialEntry>
        size="small"
        bordered
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={materials}
        scroll={{ x: 1600 }}
        pagination={materials.length > 20 ? { pageSize: 20 } : false}
        expandable={{
          expandedRowRender: (row) => (
            <Space orientation="vertical" size="small" style={{ width: '100%' }}>
              {row.values.length === 0 ? (
                <Alert
                  type="warning"
                  showIcon
                  title="هیچ مقداری برای این ماده ثبت نشده است؛ همهٔ عناصر «نامشخص» هستند."
                />
              ) : (
                <Table<ReferenceValueEntry>
                  size="small"
                  bordered
                  rowKey="element"
                  columns={valueColumns}
                  dataSource={row.values}
                  pagination={false}
                />
              )}
              <Text type="secondary">
                هر عنصری که در این جدول نیست «نامشخص» است و هرگز با صفر جایگزین نمی‌شود.
              </Text>
            </Space>
          ),
        }}
        locale={{ emptyText: 'هنوز مادهٔ مرجعی ثبت نشده است.' }}
      />

      <Modal
        open={createOpen}
        title="ثبت مادهٔ مرجع"
        okText="ثبت"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => createForm.submit()}
        onCancel={() => setCreateOpen(false)}
        destroyOnHidden
      >
        <Form form={createForm} layout="vertical" onFinish={(values) => void submitCreate(values)}>
          <Form.Item name="code" label="کد ماده" rules={[{ required: true, message: 'اجباری است.' }]}>
            <Input dir="ltr" />
          </Form.Item>
          <Form.Item name="name" label="نام">
            <Input />
          </Form.Item>
          <Space wrap>
            <Form.Item name="kind" label="نوع">
              <Select
                style={{ width: 160 }}
                options={[
                  { value: '', label: 'نامشخص' },
                  { value: 'crm', label: 'CRM' },
                  { value: 'lcs', label: 'LCS' },
                  { value: 'icv', label: 'ICV' },
                  { value: 'ccv', label: 'CCV' },
                  { value: 'other', label: 'سایر' },
                ]}
              />
            </Form.Item>
            <Form.Item name="batch" label="شمارهٔ بچ">
              <Input dir="ltr" style={{ width: 160 }} />
            </Form.Item>
            <Form.Item name="certificate_ref" label="شمارهٔ گواهی">
              <Input dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="matrix" label="ماتریس">
              <Input style={{ width: 160 }} />
            </Form.Item>
          </Space>
          <Space wrap>
            <Form.Item name="valid_from" label="معتبر از">
              <Input type="date" dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="valid_to" label="معتبر تا">
              <Input type="date" dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="is_certified" label="گواهی‌شده" valuePropName="checked" initialValue>
              <Switch />
            </Form.Item>
          </Space>
          <Form.Item name="note" label="یادداشت">
            <Input.TextArea rows={2} maxLength={500} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        open={valueTarget !== null}
        title={`ثبت مقدار گواهی‌شده — ${valueTarget?.code ?? ''}`}
        okText="ثبت مقدار"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => valueForm.submit()}
        onCancel={() => setValueTarget(null)}
        destroyOnHidden
      >
        <Form form={valueForm} layout="vertical" onFinish={(values) => void submitValue(values)}>
          <Space wrap>
            <Form.Item name="element" label="عنصر" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Input dir="ltr" style={{ width: 110 }} />
            </Form.Item>
            <Form.Item name="certified_value" label="مقدار گواهی‌شده" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Input dir="ltr" style={{ width: 160 }} />
            </Form.Item>
            <Form.Item name="unit" label="واحد" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Input dir="ltr" style={{ width: 110 }} />
            </Form.Item>
            <Form.Item name="uncertainty" label="عدم قطعیت (اختیاری)">
              <Input dir="ltr" style={{ width: 160 }} />
            </Form.Item>
          </Space>
          <Text type="secondary">مقدار صفر یا منفی پذیرفته نمی‌شود؛ نبود مقدار یعنی «نامشخص».</Text>
        </Form>
      </Modal>

      <Modal
        open={checkTarget !== null}
        title={`بررسی مقدار عنصر — ${checkTarget?.code ?? ''}`}
        footer={null}
        onCancel={() => {
          setCheckTarget(null);
          setCheckedElement('');
        }}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Input
            placeholder="نام عنصر، مثلاً Cu"
            dir="ltr"
            value={checkedElement}
            onChange={(event) => setCheckedElement(event.target.value)}
          />
          {checkedElement.trim() !== '' &&
            (checkedValue ? (
              <Descriptions size="small" column={1} bordered>
                <Descriptions.Item label="وضعیت">
                  <Tag color="green">مقدار ثبت شده است</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="مقدار گواهی‌شده">
                  <LatinText>{checkedValue.certified_value}</LatinText>
                </Descriptions.Item>
                <Descriptions.Item label="واحد">
                  <LatinText>{checkedValue.unit}</LatinText>
                </Descriptions.Item>
              </Descriptions>
            ) : (
              <Alert
                type="warning"
                showIcon
                title="نامشخص"
                description="برای این عنصر مقدار گواهی‌شده ثبت نشده است؛ QC این عنصر نامشخص می‌ماند و صفر در نظر گرفته نمی‌شود."
              />
            ))}
        </Space>
      </Modal>
    </Space>
  );
}
