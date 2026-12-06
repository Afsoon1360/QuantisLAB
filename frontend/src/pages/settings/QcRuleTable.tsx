import { useState } from 'react';
import {
  Alert,
  Button,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  COMPARISON_LABELS,
  QC_TYPE_LABELS,
  STATUS_LABELS,
  createQcRuleDraft,
  qcRuleAction,
  type MethodVersion,
  type QcRuleVersion,
} from '../../api/rules';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import { ApprovalModal, RulePreviewModal } from './RulePreviewPanel';

const { Text } = Typography;

const STATUS_COLORS: Record<string, string> = {
  draft: 'orange',
  approved: 'green',
  retired: 'default',
};

const QC_TYPE_OPTIONS = Object.entries(QC_TYPE_LABELS).map(([value, label]) => ({ value, label }));
const BASIS_OPTIONS = Object.entries(COMPARISON_LABELS).map(([value, label]) => ({ value, label }));

/**
 * QC rule versions (012 US1/US2/US3). The table only offers declared operations; every
 * refusal message comes from the server unchanged.
 */
export default function QcRuleTable({
  rules,
  methods,
  canManage,
  loading,
  onReload,
}: {
  rules: QcRuleVersion[];
  methods: MethodVersion[];
  canManage: boolean;
  loading: boolean;
  onReload: () => void;
}) {
  const [previewTarget, setPreviewTarget] = useState<QcRuleVersion | null>(null);
  const [approveTarget, setApproveTarget] = useState<QcRuleVersion | null>(null);
  const [noteTarget, setNoteTarget] = useState<{ rule: QcRuleVersion; action: string } | null>(null);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [form] = Form.useForm();

  const runAction = async (rule: QcRuleVersion, action: string, body: Record<string, unknown> = {}) => {
    setBusy(true);
    setError(null);
    try {
      await qcRuleAction(rule.id, action, body);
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

  const submitNote = async () => {
    if (!noteTarget) {
      return;
    }
    const ok = await runAction(noteTarget.rule, noteTarget.action, { note });
    if (ok) {
      setNoteTarget(null);
      setNote('');
    }
  };

  const submitCreate = async (values: Record<string, unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await createQcRuleDraft(values);
      message.success('پیش‌نویس قاعده ثبت شد.');
      form.resetFields();
      setCreateOpen(false);
      onReload();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت پیش‌نویس انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const columns: TableProps<QcRuleVersion>['columns'] = [
    {
      title: 'مجموعهٔ قواعد',
      dataIndex: 'rule_set_code',
      width: 170,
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
      title: 'نوع کنترل',
      dataIndex: 'qc_type',
      width: 150,
      render: (value: string) => QC_TYPE_LABELS[value] ?? value,
    },
    {
      title: 'دامنه',
      width: 150,
      render: (_, row) => (
        <Text>
          <LatinText>{row.element || 'همه'}</LatinText> / <LatinText>{row.level_code || '—'}</LatinText>
        </Text>
      ),
    },
    {
      title: 'مبنای مقایسه',
      dataIndex: 'comparison_basis',
      width: 160,
      render: (value: string) => COMPARISON_LABELS[value] ?? value,
    },
    {
      title: 'حد پایین',
      dataIndex: 'lower_limit',
      width: 110,
      render: (value: string | null) => <LatinText>{value ?? 'نامحدود'}</LatinText>,
    },
    {
      title: 'حد بالا',
      dataIndex: 'upper_limit',
      width: 110,
      render: (value: string | null) => <LatinText>{value ?? 'نامحدود'}</LatinText>,
    },
    { title: 'واحد', dataIndex: 'unit', width: 80, render: (value: string) => <LatinText>{value}</LatinText> },
    {
      title: 'تأییدکننده',
      width: 150,
      render: (_, row) =>
        row.approved_by ? (
          <Space orientation="vertical" size={0}>
            <LatinText>{row.approved_by}</LatinText>
            <Text type="secondary" style={{ fontSize: 12 }}>
              {formatDateTime(row.approved_at)}
            </Text>
          </Space>
        ) : (
          <Text type="secondary">—</Text>
        ),
    },
    {
      title: 'عملیات',
      width: 240,
      fixed: 'left',
      render: (_, row) => (
        <Space wrap size={4}>
          <Button size="small" onClick={() => setPreviewTarget(row)}>
            پیش‌نمایش
          </Button>
          {canManage && row.status === 'draft' && (
            <>
              <Button size="small" type="primary" onClick={() => setApproveTarget(row)}>
                تأیید
              </Button>
              <Button size="small" onClick={() => setNoteTarget({ rule: row, action: 'reject' })}>
                رد
              </Button>
            </>
          )}
          {canManage && row.status !== 'draft' && (
            <Button size="small" disabled={busy} onClick={() => void runAction(row, 'new-draft')}>
              ساخت نسخهٔ جدید
            </Button>
          )}
          {canManage && row.status === 'approved' && (
            <Button size="small" danger onClick={() => setNoteTarget({ rule: row, action: 'retire' })}>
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
          تغییر هر حد فقط با ساخت نسخهٔ پیش‌نویس و سپس تأیید مسئول فنی اعمال می‌شود.
        </Text>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={onReload} loading={loading}>
            تازه‌سازی
          </Button>
          {canManage && (
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateOpen(true)}>
              ثبت قاعدهٔ QC جدید
            </Button>
          )}
        </Space>
      </Space>

      {error && <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />}

      <Table<QcRuleVersion>
        size="small"
        bordered
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={rules}
        scroll={{ x: 1350 }}
        pagination={rules.length > 20 ? { pageSize: 20 } : false}
        locale={{ emptyText: 'هنوز قاعدهٔ QC ثبت نشده است.' }}
      />

      <RulePreviewModal
        rule={previewTarget}
        open={previewTarget !== null}
        onClose={() => setPreviewTarget(null)}
      />

      <ApprovalModal
        rule={approveTarget}
        open={approveTarget !== null}
        onClose={() => setApproveTarget(null)}
        onApproved={onReload}
      />

      <Modal
        open={noteTarget !== null}
        title={noteTarget?.action === 'reject' ? 'رد پیش‌نویس' : 'منسوخ‌سازی نسخهٔ مصوب'}
        okText={noteTarget?.action === 'reject' ? 'ثبت رد' : 'منسوخ کن'}
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void submitNote()}
        onCancel={() => {
          setNoteTarget(null);
          setNote('');
        }}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Text>دلیل در رویدادها ثبت می‌شود و نسخه حذف نمی‌شود.</Text>
          <Input.TextArea rows={3} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </Space>
      </Modal>

      <Modal
        open={createOpen}
        title="ثبت پیش‌نویس قاعدهٔ QC"
        width={720}
        okText="ثبت پیش‌نویس"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => form.submit()}
        onCancel={() => setCreateOpen(false)}
        destroyOnHidden
      >
        <Alert
          type="info"
          showIcon
          title="فقط فیلدهای همین فرم پذیرفته می‌شوند."
          description="حد و واحد را خودتان وارد کنید؛ هیچ محدودهٔ پیش‌فرضی وجود ندارد. خالی‌گذاشتن یک حد یعنی «نامحدود»."
          style={{ marginBottom: 16 }}
        />
        <Form form={form} layout="vertical" onFinish={(values) => void submitCreate(values)}>
          <Form.Item name="rule_set_code" label="کد مجموعهٔ قواعد" rules={[{ required: true, message: 'اجباری است.' }]}>
            <Input dir="ltr" placeholder="QC-CRM-CU" />
          </Form.Item>
          <Space wrap>
            <Form.Item name="qc_type" label="نوع کنترل" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Select options={QC_TYPE_OPTIONS} style={{ width: 230 }} />
            </Form.Item>
            <Form.Item name="comparison_basis" label="مبنای مقایسه" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Select options={BASIS_OPTIONS} style={{ width: 210 }} />
            </Form.Item>
          </Space>
          <Space wrap>
            <Form.Item name="element" label="عنصر">
              <Input dir="ltr" style={{ width: 100 }} />
            </Form.Item>
            <Form.Item name="level_code" label="سطح">
              <Input style={{ width: 140 }} />
            </Form.Item>
            <Form.Item name="unit" label="واحد" rules={[{ required: true, message: 'اجباری است.' }]}>
              <Input dir="ltr" style={{ width: 100 }} />
            </Form.Item>
          </Space>
          <Space wrap>
            <Form.Item name="lower_limit" label="حد پایین (خالی = نامحدود)">
              <Input dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="upper_limit" label="حد بالا (خالی = نامحدود)">
              <Input dir="ltr" style={{ width: 180 }} />
            </Form.Item>
          </Space>
          <Space wrap>
            <Form.Item name="concentration_floor" label="کف غلظت (اختیاری)">
              <Input dir="ltr" style={{ width: 180 }} />
            </Form.Item>
            <Form.Item name="concentration_floor_limit" label="معیار نزدیک LOQ (اختیاری)">
              <Input dir="ltr" style={{ width: 200 }} />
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
