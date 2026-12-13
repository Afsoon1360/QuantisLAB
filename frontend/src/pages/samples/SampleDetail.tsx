import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Checkbox,
  Descriptions,
  Form,
  Input,
  List,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { ArrowLeftOutlined, StopOutlined } from '@ant-design/icons';
import { Link, useParams } from 'react-router-dom';

import {
  ApiError,
  changeStatus,
  createTestRequest,
  fetchSample,
  fetchTestTypes,
  voidSample,
  type SampleDetailPayload,
  type SampleStatus,
  type TestRequestEntry,
  type TestTypeEntry,
} from '../../api/samples';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import { STATUS_COLORS } from './SampleList';

const { Text, Title } = Typography;

const requestColumns: TableProps<TestRequestEntry>['columns'] = [
  {
    title: 'نوع آزمون',
    dataIndex: 'test_type_code',
    width: 120,
    render: (value: string) => <LatinText>{value}</LatinText>,
  },
  {
    title: 'روش',
    dataIndex: 'method_label',
    width: 160,
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'عناصر درخواستی',
    dataIndex: 'requested_elements',
    render: (elements: string[], row) =>
      elements.length ? (
        <Space size={4} wrap>
          {elements.map((symbol) => (
            <Tag key={symbol}>
              <LatinText>{symbol}</LatinText>
            </Tag>
          ))}
        </Space>
      ) : (
        <Tag color="orange">{row.element_warning ? 'بدون عنصر — با هشدار' : 'بدون عنصر'}</Tag>
      ),
  },
  {
    title: 'وضعیت',
    dataIndex: 'status_label',
    width: 130,
    render: (value: string) => <Tag>{value}</Tag>,
  },
  {
    title: 'ثبت‌کننده',
    dataIndex: 'requested_by',
    width: 130,
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'زمان',
    dataIndex: 'created_at',
    width: 160,
    render: (value: string) => formatDateTime(value),
  },
];

/**
 * One sample (017 US1/US2): its requests, its status trail and the next allowed steps.
 * Only the steps the server offers are shown; the server still checks every one.
 */
export default function SampleDetail() {
  const params = useParams();
  const sampleId = Number(params.id);
  const { user } = useAuth();
  const canVoid =
    (user?.capabilities ?? []).includes('results.approve') ||
    (user?.capabilities ?? []).includes('rules.approve');

  const [data, setData] = useState<SampleDetailPayload | null>(null);
  const [testTypes, setTestTypes] = useState<TestTypeEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [requestOpen, setRequestOpen] = useState(false);
  const [voidOpen, setVoidOpen] = useState(false);
  const [voidReason, setVoidReason] = useState('');
  const [stepReason, setStepReason] = useState('');
  const [nextStatus, setNextStatus] = useState<SampleStatus | undefined>(undefined);
  const [requestForm] = Form.useForm();

  const load = useCallback(async () => {
    if (!Number.isFinite(sampleId)) {
      return;
    }
    try {
      const payload = await fetchSample(sampleId);
      setData(payload);
      setError(null);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'دریافت نمونه انجام نشد.');
    }
  }, [sampleId]);

  useEffect(() => {
    void load();
    void fetchTestTypes()
      .then((payload) => setTestTypes(payload.test_types))
      .catch(() => setTestTypes([]));
  }, [load]);

  const submitStep = async () => {
    if (!nextStatus) {
      setError('وضعیت بعدی را انتخاب کنید.');
      return;
    }
    setBusy(true);
    try {
      await changeStatus(sampleId, {
        status: nextStatus,
        reason: stepReason,
        allow_backward: true,
      });
      message.success('وضعیت نمونه ثبت شد.');
      setStepReason('');
      setNextStatus(undefined);
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تغییر وضعیت انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const submitRequest = async () => {
    const values = await requestForm.validateFields();
    setBusy(true);
    try {
      await createTestRequest(sampleId, {
        test_type: values.test_type,
        requested_elements: (values.elements ?? []) as string[],
        note: values.note ?? '',
        confirm_duplicate: Boolean(values.confirm_duplicate),
      });
      message.success('درخواست آزمون ثبت شد.');
      requestForm.resetFields();
      setRequestOpen(false);
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت درخواست انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const submitVoid = async () => {
    setBusy(true);
    try {
      await voidSample(sampleId, voidReason);
      message.success('نمونه باطل شد؛ سابقه حفظ می‌شود.');
      setVoidOpen(false);
      setVoidReason('');
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'باطل‌سازی انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  if (!data) {
    return (
      <div dir="rtl">
        {error ? <Alert type="error" showIcon title={error} /> : <Text>در حال دریافت…</Text>}
        <div style={{ marginTop: 12 }}>
          <Link to="/samples">
            <ArrowLeftOutlined /> بازگشت به فهرست
          </Link>
        </div>
      </div>
    );
  }

  const sample = data.sample;

  return (
    <div dir="rtl">
      <Space style={{ width: '100%', justifyContent: 'space-between' }} wrap>
        <div>
          <Title level={4} style={{ marginBottom: 0 }}>
            نمونهٔ <LatinText>{sample.reception_number}</LatinText>
          </Title>
          <Space size={8}>
            <Tag color={STATUS_COLORS[sample.status] ?? 'default'}>{sample.status_label}</Tag>
            <Text type="secondary">{sample.jalali_date}</Text>
          </Space>
        </div>
        <Space>
          <Link to="/samples">
            <Button icon={<ArrowLeftOutlined />}>بازگشت</Button>
          </Link>
          {canVoid && sample.status !== 'voided' && sample.status !== 'reported' ? (
            <Button danger icon={<StopOutlined />} onClick={() => setVoidOpen(true)}>
              باطل‌سازی
            </Button>
          ) : null}
        </Space>
      </Space>

      {error ? (
        <Alert
          type="error"
          showIcon
          closable
          title={error}
          style={{ marginTop: 12 }}
          onClose={() => setError(null)}
        />
      ) : null}

      <Card style={{ marginTop: 16 }} title="مشخصات پذیرش">
        <Descriptions size="small" column={2} bordered>
          <Descriptions.Item label="پروژه">
            {sample.project_code}
          </Descriptions.Item>
          <Descriptions.Item label="پرونده">
            {sample.case && sample.case_code ? (
              <Link to={`/cases/${sample.case}`}>{sample.case_code}</Link>
            ) : (
              '—'
            )}
          </Descriptions.Item>
          <Descriptions.Item label="شناسهٔ مشتری">
            {sample.client_reference ? <LatinText>{sample.client_reference}</LatinText> : '—'}
          </Descriptions.Item>
          <Descriptions.Item label="منشأ">
            {sample.origin === 'internal' ? 'داخلی' : 'خارجی'}
          </Descriptions.Item>
          <Descriptions.Item label="زمان پذیرش">
            {formatDateTime(sample.accepted_at)}
          </Descriptions.Item>
          <Descriptions.Item label="آورنده">
            {sample.bringer?.name || '—'}
          </Descriptions.Item>
          {sample.status === 'voided' ? (
            <Descriptions.Item label="دلیل باطل‌سازی" span={2}>
              {sample.void_reason}
            </Descriptions.Item>
          ) : null}
        </Descriptions>
      </Card>

      <Card style={{ marginTop: 16 }} title="گام وضعیت">
        {data.next_statuses.length === 0 ? (
          <Text type="secondary">برای این وضعیت گام بعدی تعریف نشده است.</Text>
        ) : (
          <Space wrap>
            <Select
              style={{ minWidth: 220 }}
              placeholder="وضعیت بعدی"
              value={nextStatus}
              onChange={setNextStatus}
              options={data.next_statuses.map((value) => ({
                value,
                label: data.status_labels[value] ?? value,
              }))}
            />
            <Input
              style={{ width: 280 }}
              placeholder="دلیل (برای بازگشت یا باطل‌سازی اجباری است)"
              value={stepReason}
              onChange={(event) => setStepReason(event.target.value)}
            />
            <Button type="primary" loading={busy} onClick={() => void submitStep()}>
              ثبت گام
            </Button>
          </Space>
        )}
      </Card>

      <Card
        style={{ marginTop: 16 }}
        title="درخواست‌های آزمون"
        extra={
          sample.status !== 'voided' ? (
            <Button onClick={() => setRequestOpen(true)}>درخواست تازه</Button>
          ) : null
        }
        styles={{ body: { padding: 0 } }}
      >
        <Table<TestRequestEntry>
          size="small"
          bordered
          rowKey="id"
          columns={requestColumns}
          dataSource={data.requests}
          pagination={false}
          scroll={{ x: 900 }}
          locale={{ emptyText: 'برای این نمونه درخواست آزمون ثبت نشده است.' }}
        />
      </Card>

      <Card style={{ marginTop: 16 }} title="تاریخچهٔ وضعیت">
        <List
          size="small"
          dataSource={data.status_events}
          locale={{ emptyText: 'تغییر وضعیتی ثبت نشده است.' }}
          renderItem={(event) => (
            <List.Item>
              <Space wrap>
                <Text>{data.status_labels[event.to_status] ?? event.to_status}</Text>
                <Text type="secondary">
                  از {data.status_labels[event.from_status] ?? (event.from_status || '—')}
                </Text>
                {event.reason ? <Text>— {event.reason}</Text> : null}
                <Text type="secondary">{formatDateTime(event.created_at)}</Text>
                {event.actor ? <LatinText>{event.actor}</LatinText> : null}
              </Space>
            </List.Item>
          )}
        />
      </Card>

      <Modal
        open={requestOpen}
        title="درخواست آزمون تازه"
        okText="ثبت درخواست"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void submitRequest()}
        onCancel={() => setRequestOpen(false)}
        destroyOnHidden
      >
        <Form form={requestForm} layout="vertical">
          <Form.Item
            name="test_type"
            label="نوع آزمون"
            rules={[{ required: true, message: 'نوع آزمون را انتخاب کنید.' }]}
          >
            <Select
              placeholder="نوع آزمون"
              options={testTypes.map((item) => ({
                value: item.id,
                label: `${item.code} — ${item.name}`,
              }))}
              notFoundContent="نوع آزمون فعالی ثبت نشده است."
            />
          </Form.Item>
          <Form.Item
            name="elements"
            label="عناصر درخواستی"
            extra="هر عنصر باید در فهرست عناصر روش یا فهرست عناصر فعال باشد؛ سرور آن را بررسی می‌کند."
          >
            <Select mode="tags" placeholder="مثلاً Cu" tokenSeparators={[',', ' ']} />
          </Form.Item>
          <Form.Item name="note" label="یادداشت">
            <Input />
          </Form.Item>
          <Form.Item name="confirm_duplicate" valuePropName="checked">
            <Checkbox>ثبت تکراری را صریحاً تأیید می‌کنم</Checkbox>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        open={voidOpen}
        title="باطل‌سازی نمونه"
        okText="باطل کن"
        okButtonProps={{ danger: true }}
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void submitVoid()}
        onCancel={() => setVoidOpen(false)}
        destroyOnHidden
      >
        <Alert
          type="warning"
          showIcon
          title="نمونه حذف نمی‌شود؛ فقط باطل می‌شود و سابقهٔ آن خواندنی می‌ماند."
          style={{ marginBottom: 12 }}
        />
        <Input.TextArea
          rows={3}
          placeholder="دلیل باطل‌سازی"
          value={voidReason}
          onChange={(event) => setVoidReason(event.target.value)}
        />
      </Modal>
    </div>
  );
}
