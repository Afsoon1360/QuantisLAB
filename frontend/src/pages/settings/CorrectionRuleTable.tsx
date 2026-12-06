import { useState } from 'react';
import { Alert, Button, Form, Input, Modal, Select, Space, Table, Tag, Typography, message } from 'antd';
import type { TableProps } from 'antd';
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  CORRECTION_TYPE_LABELS,
  STATUS_LABELS,
  correctionRuleAction,
  createCorrectionRuleDraft,
  type CorrectionRuleVersion,
  type MethodVersion,
} from '../../api/rules';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

const STATUS_COLORS: Record<string, string> = {
  draft: 'orange',
  approved: 'green',
  retired: 'default',
};

const TYPE_OPTIONS = Object.entries(CORRECTION_TYPE_LABELS).map(([value, label]) => ({
  value,
  label,
}));

/** Correction rule versions (012 US1/US3): only the three permitted correction types. */
export default function CorrectionRuleTable({
  rules,
  methods,
  canManage,
  loading,
  onReload,
}: {
  rules: CorrectionRuleVersion[];
  methods: MethodVersion[];
  canManage: boolean;
  loading: boolean;
  onReload: () => void;
}) {
  const [createOpen, setCreateOpen] = useState(false);
  const [approveTarget, setApproveTarget] = useState<CorrectionRuleVersion | null>(null);
  const [note, setNote] = useState('');
  const [noteTarget, setNoteTarget] = useState<CorrectionRuleVersion | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form] = Form.useForm();

  const runAction = async (rule: CorrectionRuleVersion, action: string, body: Record<string, unknown> = {}) => {
    setBusy(true);
    setError(null);
    try {
      await correctionRuleAction(rule.id, action, body);
      message.success('عملیات انجام شد.');
      onReload();
      return true;
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'عملیات انجام نشد.');
      return false;
    } finally {
      setBusy(false);
    }
  };

  const approve = async () => {
    if (!approveTarget) {
      return;
    }
    const ok = await runAction(approveTarget, 'approve', { note });
    if (ok) {
      setApproveTarget(null);
      setNote('');
    }
  };

  const submitCreate = async (values: Record<string, unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await createCorrectionRuleDraft(values);
      message.success('پیش‌نویس قاعدهٔ تصحیح ثبت شد.');
      form.resetFields();
      setCreateOpen(false);
      onReload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت پیش‌نویس انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const columns: TableProps<CorrectionRuleVersion>['columns'] = [
    {
      title: 'مجموعهٔ قواعد',
      dataIndex: 'rule_set_code',
      width: 180,
      render: (value: string, row) => (
        <Space orientation="vertical" size={0}>
          <LatinText>{value}</LatinText>
          <Text type="secondary" style={{ fontSize: 12 }}>
            نسخهٔ {row.version_number}
          </Text>
        </Space>
      ),
    },
    {
      title: 'وضعیت',
      dataIndex: 'status',
      width: 100,
      render: (status: string) => <Tag color={STATUS_COLORS[status]}>{STATUS_LABELS[status as 'draft']}</Tag>,
    },
    {
      title: 'نوع تصحیح',
      dataIndex: 'correction_type',
      width: 180,
      render: (value: string) => CORRECTION_TYPE_LABELS[value] ?? value,
    },
    { title: 'واحد', dataIndex: 'unit', width: 90, render: (value: string) => <LatinText>{value}</LatinText> },
    {
      title: 'کمینهٔ مشاهده',
      dataIndex: 'min_observed',
      width: 140,
      render: (value: string | null) => <LatinText>{value ?? '—'}</LatinText>,
    },
    {
      title: 'بیشینهٔ ضریب',
      dataIndex: 'max_factor',
      width: 130,
      render: (value: string | null) => <LatinText>{value ?? '—'}</LatinText>,
    },
    {
      title: 'هم‌واحدی اجباری',
      dataIndex: 'requires_unit_match',
      width: 130,
      render: (value: boolean) => (value ? <Tag color="blue">بله</Tag> : <Tag>خیر</Tag>),
    },
    {
      title: 'برون‌یابی',
      dataIndex: 'allow_extrapolation',
      width: 110,
      render: () => <Tag color="red">ممنوع</Tag>,
    },
    {
      title: 'عملیات',
      width: 220,
      fixed: 'left',
      render: (_, row) => (
        <Space wrap size={4}>
          {canManage && row.status === 'draft' && (
            <>
              <Button size="small" type="primary" onClick={() => setApproveTarget(row)}>
                تأیید
              </Button>
              <Button size="small" danger onClick={() => setNoteTarget(row)}>
                منسوخ‌سازی/رد
              </Button>
            </>
          )}
          {canManage && row.status !== 'draft' && (
            <Button size="small" disabled={busy} onClick={() => void runAction(row, 'new-draft')}>
              ساخت نسخهٔ جدید
            </Button>
          )}
          {canManage && row.status === 'approved' && (
            <Button size="small" danger onClick={() => setNoteTarget(row)}>
              منسوخ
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
          تصحیح فقط از نوع‌های مجاز است؛ فرمول آزاد و برون‌یابی در هیچ نسخه‌ای پذیرفته نمی‌شود.
        </Text>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={onReload} loading={loading}>
            تازه‌سازی
          </Button>
          {canManage && (
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>
              ثبت قاعدهٔ تصحیح جدید
            </Button>
          )}
        </Space>
      </Space>

      {error && <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />}

      <Table<CorrectionRuleVersion>
        size="small"
        bordered
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={rules}
        scroll={{ x: 1250 }}
        pagination={rules.length > 20 ? { pageSize: 20 } : false}
        locale={{ emptyText: 'هنوز قاعدهٔ تصحیحی ثبت نشده است.' }}
      />

      <Modal
        open={approveTarget !== null}
        title="تأیید نسخهٔ قاعدهٔ تصحیح"
        okText="تأیید نهایی"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void approve()}
        onCancel={() => setApproveTarget(null)}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Text>تأیید با کاربر، زمان و نقش در رویدادها ثبت می‌شود و نسخه ثابت می‌ماند.</Text>
          <Input.TextArea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </Space>
      </Modal>

      <Modal
        open={noteTarget !== null}
        title="منسوخ‌سازی نسخه"
        okText="منسوخ کن"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={async () => {
          if (noteTarget) {
            await runAction(noteTarget, 'retire', { note });
            setNoteTarget(null);
            setNote('');
          }
        }}
        onCancel={() => setNoteTarget(null)}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Text>دلیل ثبت می‌شود؛ نسخه حذف نمی‌شود.</Text>
          <Input.TextArea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </Space>
      </Modal>

      <Modal
        open={createOpen}
        title="ثبت پیش‌نویس قاعدهٔ تصحیح"
        width={680}
        okText="ثبت پیش‌نویس"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => form.submit()}
        onCancel={() => setCreateOpen(false)}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={(values) => void submitCreate(values)}>
          <Form.Item name="rule_set_code" label="کد مجموعهٔ قواعد" rules={[{ required: true, message: 'اجباری است.' }]}>
            <Input dir="ltr" placeholder="CORR-DILUTION" />
          </Form.Item>
          <Space wrap>
            <Form.Item name="correction_type" label="نوع تصحیح" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Select options={TYPE_OPTIONS} style={{ width: 230 }} />
            </Form.Item>
            <Form.Item name="unit" label="واحد" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Input dir="ltr" style={{ width: 120 }} />
            </Form.Item>
          </Space>
          <Space wrap>
            <Form.Item name="min_observed" label="کمینهٔ مشاهده (اختیاری)">
              <Input dir="ltr" style={{ width: 190 }} />
            </Form.Item>
            <Form.Item name="max_factor" label="بیشینهٔ ضریب (اختیاری)">
              <Input dir="ltr" style={{ width: 190 }} />
            </Form.Item>
          </Space>
          <Form.Item name="method_version_id" label="نسخهٔ روش مرتبط (اختیاری)">
            <Select
              allowClear
              options={methods.map((method) => ({
                value: method.id,
                label: `${method.method_code} v${method.version_number} (${STATUS_LABELS[method.status]})`,
              }))}
            />
          </Form.Item>
          <Form.Item name="note" label="یادداشت">
            <Input.TextArea rows={2} maxLength={500} />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
