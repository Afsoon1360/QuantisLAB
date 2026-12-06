import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Input,
  Modal,
  Select,
  Space,
  Spin,
  Table,
  Tabs,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { PlusOutlined, ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  EXECUTION_MODE_LABELS,
  STATUS_LABELS,
  fetchCorrectionRules,
  fetchMethods,
  fetchQcRules,
  fetchReferenceMaterials,
  methodAction,
  type CorrectionRuleVersion,
  type ExecutionMode,
  type MethodVersion,
  type QcRuleVersion,
  type ReferenceMaterialEntry,
} from '../../api/rules';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';
import { formatDateTime } from '../../utils/format';
import CorrectionRuleTable from './CorrectionRuleTable';
import MethodVersionForm from './MethodVersionForm';
import QcRuleTable from './QcRuleTable';
import ReferenceMaterialPage from './ReferenceMaterialPage';

const { Text, Title } = Typography;

const STATUS_COLORS: Record<string, string> = {
  draft: 'orange',
  approved: 'green',
  retired: 'default',
};

const MODE_TAG_COLORS: Record<string, string> = {
  off: 'default',
  preview: 'blue',
  approved_auto: 'green',
};

const STATUS_FILTER_OPTIONS = [
  { value: 'all', label: 'همهٔ وضعیت‌ها' },
  { value: 'draft', label: 'پیش‌نویس' },
  { value: 'approved', label: 'مصوب' },
  { value: 'retired', label: 'منسوخ' },
];

/**
 * Rules and scientific settings (012). The server enforces every permission; this page
 * only decides what to show. Nothing here writes a scientific default.
 */
export default function RulesPage() {
  const { user } = useAuth();
  const canManage = (user?.capabilities ?? []).includes('rules.approve');

  const [methods, setMethods] = useState<MethodVersion[]>([]);
  const [qcRules, setQcRules] = useState<QcRuleVersion[]>([]);
  const [corrections, setCorrections] = useState<CorrectionRuleVersion[]>([]);
  const [materials, setMaterials] = useState<ReferenceMaterialEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState('all');
  const [elementFilter, setElementFilter] = useState('');

  const [formOpen, setFormOpen] = useState(false);
  const [formTarget, setFormTarget] = useState<MethodVersion | null>(null);
  const [noteTarget, setNoteTarget] = useState<{ method: MethodVersion; action: string } | null>(null);
  const [note, setNote] = useState('');
  const [modeTarget, setModeTarget] = useState<MethodVersion | null>(null);
  const [mode, setMode] = useState<ExecutionMode>('off');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [methodPayload, qcPayload, correctionPayload, materialPayload] = await Promise.all([
        fetchMethods(),
        fetchQcRules(),
        fetchCorrectionRules(),
        fetchReferenceMaterials(),
      ]);
      setMethods(methodPayload.versions);
      setQcRules(qcPayload.versions);
      setCorrections(correctionPayload.versions);
      setMaterials(materialPayload.materials);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت قواعد انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const visibleMethods = useMemo(() => {
    const element = elementFilter.trim().toLowerCase();
    return methods.filter((method) => {
      if (statusFilter !== 'all' && method.status !== statusFilter) {
        return false;
      }
      if (element) {
        return method.wavelengths.some((row) => row.element.toLowerCase() === element);
      }
      return true;
    });
  }, [elementFilter, methods, statusFilter]);

  const runMethodAction = async (method: MethodVersion, action: string, body: Record<string, unknown> = {}) => {
    setBusy(true);
    try {
      await methodAction(method.id, action, body);
      message.success('عملیات انجام شد.');
      await load();
      return true;
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'عملیات انجام نشد.');
      return false;
    } finally {
      setBusy(false);
    }
  };

  const columns: TableProps<MethodVersion>['columns'] = [
    {
      title: 'کد روش',
      dataIndex: 'method_code',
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
    { title: 'نام روش', dataIndex: 'method_name' },
    {
      title: 'وضعیت',
      dataIndex: 'status',
      width: 100,
      render: (status: string) => <Tag color={STATUS_COLORS[status]}>{STATUS_LABELS[status as 'draft']}</Tag>,
    },
    {
      title: 'حالت اجرا',
      dataIndex: 'execution_mode',
      width: 130,
      render: (value: string) => (
        <Tag color={MODE_TAG_COLORS[value]}>{EXECUTION_MODE_LABELS[value as ExecutionMode]}</Tag>
      ),
    },
    {
      title: 'طول‌موج‌ها',
      width: 200,
      render: (_, row) =>
        row.wavelengths.length === 0 ? (
          <Text type="secondary">ثبت نشده</Text>
        ) : (
          <Space wrap size={4}>
            {row.wavelengths.map((entry) => (
              <Tag key={entry.element}>
                {entry.element} <LatinText>{entry.base_wavelength_nm}</LatinText>
              </Tag>
            ))}
          </Space>
        ),
    },
    {
      title: 'اعتبار',
      width: 190,
      render: (_, row) => (
        <Text>
          <LatinText>{row.valid_from ?? '—'}</LatinText> تا <LatinText>{row.valid_to ?? '—'}</LatinText>
        </Text>
      ),
    },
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
      width: 300,
      fixed: 'left',
      render: (_, row) => (
        <Space wrap size={4}>
          {canManage && row.status === 'draft' && (
            <Button
              size="small"
              onClick={() => {
                setFormTarget(row);
                setFormOpen(true);
              }}
            >
              ویرایش پیش‌نویس
            </Button>
          )}
          {canManage && row.status === 'draft' && (
            <>
              <Button
                size="small"
                type="primary"
                onClick={() => setNoteTarget({ method: row, action: 'approve' })}
              >
                تأیید
              </Button>
              <Button size="small" onClick={() => setNoteTarget({ method: row, action: 'reject' })}>
                رد
              </Button>
            </>
          )}
          {canManage && row.status !== 'draft' && (
            <Button size="small" disabled={busy} onClick={() => void runMethodAction(row, 'new-draft')}>
              ساخت نسخهٔ جدید
            </Button>
          )}
          {canManage && row.status === 'approved' && (
            <>
              <Button
                size="small"
                onClick={() => {
                  setModeTarget(row);
                  setMode(row.execution_mode);
                }}
              >
                حالت اجرا
              </Button>
              <Button size="small" danger onClick={() => setNoteTarget({ method: row, action: 'retire' })}>
                منسوخ
              </Button>
            </>
          )}
        </Space>
      ),
    },
  ];

  const methodTab = (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      <Space wrap>
        <Select
          value={statusFilter}
          options={STATUS_FILTER_OPTIONS}
          style={{ width: 170 }}
          onChange={setStatusFilter}
        />
        <Input
          placeholder="فیلتر عنصر، مثلاً Cu"
          dir="ltr"
          style={{ width: 180 }}
          value={elementFilter}
          onChange={(event) => setElementFilter(event.target.value)}
        />
        <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
          تازه‌سازی
        </Button>
        {canManage && (
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              setFormTarget(null);
              setFormOpen(true);
            }}
          >
            ثبت نسخهٔ جدید روش
          </Button>
        )}
      </Space>

      <Table<MethodVersion>
        size="small"
        bordered
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={visibleMethods}
        scroll={{ x: 1400 }}
        expandable={{
          expandedRowRender: (row) =>
            row.wavelengths.length === 0 ? (
              <Text type="secondary">هیچ طول‌موج مبنایی ثبت نشده است؛ ارزیابی عناصر امکان‌پذیر نیست.</Text>
            ) : (
              <Space wrap>
                {row.wavelengths.map((entry) => (
                  <Tag key={entry.element}>
                    {entry.element}: <LatinText>{entry.base_wavelength_nm}</LatinText>{' '}
                    <LatinText>{entry.unit}</LatinText>
                  </Tag>
                ))}
              </Space>
            ),
        }}
        pagination={visibleMethods.length > 20 ? { pageSize: 20 } : false}
        locale={{ emptyText: 'هیچ روشی با این فیلتر پیدا نشد.' }}
      />
    </Space>
  );

  return (
    <Space orientation="vertical" size="large" style={{ width: '100%' }}>
      <Space style={{ justifyContent: 'space-between', width: '100%' }} wrap>
        <Title level={4} style={{ margin: 0 }}>
          روش‌ها، QC و ضرایب تصحیح
        </Title>
        {!canManage && <Tag color="orange">دسترسی فقط‌خواندنی</Tag>}
      </Space>

      <Alert
        type="info"
        showIcon
        title="تغییر هر حد یا ضریب فقط با ساخت نسخهٔ پیش‌نویس و تأیید مسئول فنی انجام می‌شود."
        description="نسخهٔ مصوب هرگز درجا ویرایش نمی‌شود؛ پیش‌نمایش‌های عددی ساختگی‌اند و هیچ نتیجه یا ارزیابی رسمی نمی‌سازند."
      />

      {error && <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} />}

      {loading && methods.length === 0 ? (
        <Space style={{ padding: 32 }}>
          <Spin />
          <Text>در حال دریافت قواعد…</Text>
        </Space>
      ) : (
        <Card>
          <Tabs
            items={[
              { key: 'methods', label: 'روش‌ها', children: methodTab },
              {
                key: 'qc',
                label: 'قواعد QC',
                children: (
                  <QcRuleTable
                    rules={qcRules}
                    methods={methods}
                    canManage={canManage}
                    loading={loading}
                    onReload={() => void load()}
                  />
                ),
              },
              {
                key: 'corrections',
                label: 'قواعد تصحیح',
                children: (
                  <CorrectionRuleTable
                    rules={corrections}
                    methods={methods}
                    canManage={canManage}
                    loading={loading}
                    onReload={() => void load()}
                  />
                ),
              },
              {
                key: 'reference',
                label: 'مواد مرجع',
                children: (
                  <ReferenceMaterialPage
                    materials={materials}
                    canManage={canManage}
                    loading={loading}
                    onReload={() => void load()}
                  />
                ),
              },
            ]}
          />
        </Card>
      )}

      <MethodVersionForm
        open={formOpen}
        method={formTarget}
        onClose={() => setFormOpen(false)}
        onSaved={() => void load()}
      />

      <Modal
        open={noteTarget !== null}
        title={
          noteTarget?.action === 'approve'
            ? 'تأیید نسخهٔ روش'
            : noteTarget?.action === 'reject'
              ? 'رد پیش‌نویس روش'
              : 'منسوخ‌سازی نسخهٔ روش'
        }
        okText={noteTarget?.action === 'approve' ? 'تأیید' : noteTarget?.action === 'reject' ? 'ثبت رد' : 'منسوخ کن'}
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={async () => {
          if (!noteTarget) {
            return;
          }
          const ok = await runMethodAction(noteTarget.method, noteTarget.action, { note });
          if (ok) {
            setNoteTarget(null);
            setNote('');
          }
        }}
        onCancel={() => setNoteTarget(null)}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Text>
            کاربر، زمان و نقش در رویدادها ثبت می‌شود. نسخهٔ مصوب ثابت می‌ماند و برای تغییر باید نسخهٔ
            جدید ساخته شود.
          </Text>
          <Input.TextArea rows={3} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </Space>
      </Modal>

      <Modal
        open={modeTarget !== null}
        title={`حالت اجرای روش ${modeTarget?.method_code ?? ''}`}
        okText="اعمال"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={async () => {
          if (!modeTarget) {
            return;
          }
          const ok = await runMethodAction(modeTarget, 'execution-mode', { mode, note });
          if (ok) {
            setModeTarget(null);
            setNote('');
          }
        }}
        onCancel={() => setModeTarget(null)}
        destroyOnHidden
      >
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Text>
            پیش‌فرض هر روش «خاموش» است. «خودکار مصوب» فقط برای نسخهٔ غیرفرضی و مصوب مجاز است.
          </Text>
          <Select
            value={mode}
            style={{ width: 220 }}
            onChange={(value) => setMode(value)}
            options={(Object.keys(EXECUTION_MODE_LABELS) as ExecutionMode[]).map((key) => ({
              value: key,
              label: EXECUTION_MODE_LABELS[key],
            }))}
          />
          <Input.TextArea rows={2} maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
        </Space>
      </Modal>
    </Space>
  );
}
