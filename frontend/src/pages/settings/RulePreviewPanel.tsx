import { useCallback, useMemo, useState } from 'react';
import { Alert, Button, Descriptions, Input, Modal, Space, Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';

import {
  ApiError,
  qcRuleAction,
  previewRule,
  type PreviewConflict,
  type PreviewResult,
  type QcRuleVersion,
} from '../../api/rules';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

export const PREVIEW_NOTICE = 'نمونهٔ آموزشی، نه دادهٔ آزمایشگاه';

const QC_KIND_OPTIONS = [
  { value: 'recovery', label: 'بازیابی (ICV/CCV/LCS/CRM)' },
  { value: 'blank', label: 'بلنک' },
  { value: 'matrix_spike', label: 'نمونهٔ افزوده (MS/MSD)' },
  { value: 'duplicate', label: 'تکرار (RPD)' },
  { value: 'rsd', label: 'پراکندگی قرائت‌ها (RSD)' },
];

const INPUT_FIELDS: Record<string, { key: string; label: string }[]> = {
  recovery: [
    { key: 'observed', label: 'مقدار مشاهده‌شده' },
    { key: 'reference', label: 'مقدار مرجع' },
  ],
  blank: [{ key: 'observed', label: 'مقدار بلنک' }],
  matrix_spike: [
    { key: 'spiked', label: 'نمونهٔ افزوده' },
    { key: 'unspiked', label: 'نمونهٔ بدون افزودن' },
    { key: 'added', label: 'مقدار افزوده' },
  ],
  duplicate: [
    { key: 'first', label: 'قرائت اول' },
    { key: 'second', label: 'قرائت دوم' },
  ],
  rsd: [],
};

/** Synthetic inputs only; they are never stored and never touch a result record. */
function PreviewForm({
  rule,
  onResult,
  onBusyChange,
}: {
  rule: QcRuleVersion;
  onResult: (result: PreviewResult | null) => void;
  onBusyChange?: (busy: boolean) => void;
}) {
  const [qcKind, setQcKind] = useState<string>('recovery');
  const [values, setValues] = useState<Record<string, string>>({});
  const [unit, setUnit] = useState(rule.unit);
  const [concentration, setConcentration] = useState('');
  const [readings, setReadings] = useState('');
  const [result, setResult] = useState<PreviewResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const fields = INPUT_FIELDS[qcKind] ?? [];

  const run = useCallback(async () => {
    setLoading(true);
    onBusyChange?.(true);
    setError(null);
    setResult(null);
    onResult(null);
    try {
      const payload = {
        rule_id: rule.id,
        qc_kind: qcKind as 'recovery',
        unit: unit || undefined,
        concentration: concentration || null,
        ...Object.fromEntries(
          Object.entries(values)
            .filter(([, value]) => value.trim() !== '')
            .map(([key, value]) => [key, value.trim()]),
        ),
        ...(qcKind === 'rsd'
          ? {
              readings: readings
                .split(/[,،\s]+/)
                .map((entry) => entry.trim())
                .filter(Boolean),
            }
          : {}),
      };
      const preview = await previewRule(payload);
      setResult(preview);
      onResult(preview);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'پیش‌نمایش انجام نشد.');
      onResult(null);
    } finally {
      setLoading(false);
      onBusyChange?.(false);
    }
  }, [concentration, onBusyChange, onResult, qcKind, readings, rule.id, unit, values]);

  const conflictColumns: TableProps<PreviewConflict>['columns'] = useMemo(
    () => [
      { title: 'مجموعهٔ قواعد', dataIndex: 'rule_set_code', render: (v: string) => <LatinText>{v}</LatinText> },
      { title: 'نسخه', dataIndex: 'version_number', width: 90 },
    ],
    [],
  );

  return (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      <Alert type="info" showIcon title={PREVIEW_NOTICE} description="هر عدد این بخش ساختگی است و هیچ نتیجه یا ارزیابی رسمی نمی‌سازد." />

      <Space wrap>
        <label>
          <Text>نوع کنترل: </Text>
          <select
            value={qcKind}
            onChange={(event) => {
              setQcKind(event.target.value);
              setValues({});
              setResult(null);
              onResult(null);
            }}
            style={{ padding: '4px 8px', borderRadius: 6 }}
          >
            {QC_KIND_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          <Text>واحد: </Text>
          <Input
            size="small"
            style={{ width: 110 }}
            value={unit}
            onChange={(event) => setUnit(event.target.value)}
          />
        </label>
        <label>
          <Text>غلظت (اختیاری): </Text>
          <Input
            size="small"
            style={{ width: 120 }}
            value={concentration}
            onChange={(event) => setConcentration(event.target.value)}
            placeholder="—"
          />
        </label>
      </Space>

      <Space wrap>
        {fields.map((field) => (
          <label key={field.key}>
            <Text>{field.label}: </Text>
            <Input
              size="small"
              style={{ width: 130 }}
              dir="ltr"
              value={values[field.key] ?? ''}
              onChange={(event) =>
                setValues((current) => ({ ...current, [field.key]: event.target.value }))
              }
            />
          </label>
        ))}
        {qcKind === 'rsd' && (
          <label>
            <Text>قرائت‌ها (با کاما): </Text>
            <Input
              size="small"
              style={{ width: 220 }}
              dir="ltr"
              value={readings}
              onChange={(event) => setReadings(event.target.value)}
              placeholder="1.02, 1.04, 0.99"
            />
          </label>
        )}
        <Button type="primary" ghost loading={loading} onClick={() => void run()}>
          محاسبهٔ پیش‌نمایش
        </Button>
      </Space>

      {error && <Alert type="error" showIcon title={error} />}

      {result && (
        <Space orientation="vertical" size="small" style={{ width: '100%' }}>
          <Descriptions size="small" column={{ xs: 1, sm: 2 }} bordered>
            <Descriptions.Item label="مقدار محاسبه‌شده">
              <Text dir="ltr" strong>
                {result.value}
              </Text>
            </Descriptions.Item>
            <Descriptions.Item label="معیار اعمال‌شده">
              <Text dir="ltr">{result.criterion}</Text>
            </Descriptions.Item>
            <Descriptions.Item label="حد پایین">
              <Text dir="ltr">{result.lower_limit ?? 'نامحدود'}</Text>
            </Descriptions.Item>
            <Descriptions.Item label="حد بالا">
              <Text dir="ltr">{result.upper_limit ?? 'نامحدود'}</Text>
            </Descriptions.Item>
            <Descriptions.Item label="نتیجه">
              <Tag color={result.passed ? 'green' : 'orange'}>
                {result.passed ? 'در محدوده' : 'نیازمند بازبینی'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="ثبت رسمی">
              <Tag color="default">هیچ رکوردی ساخته نشد</Tag>
            </Descriptions.Item>
          </Descriptions>
          {result.note && <Alert type="warning" showIcon title={result.note} />}
          {result.warnings.map((warning) => (
            <Alert key={warning} type="warning" showIcon title={warning} />
          ))}
          {result.conflicts.length > 0 && (
            <Alert
              type="error"
              showIcon
              title="تعارض با قاعدهٔ مصوب در همین دامنه (A32)"
              description="تا رفع تعارض، تأیید این نسخه مسدود است."
            />
          )}
          {result.conflicts.length > 0 && (
            <Table<PreviewConflict>
              size="small"
              bordered
              rowKey="id"
              columns={conflictColumns}
              dataSource={result.conflicts}
              pagination={false}
            />
          )}
        </Space>
      )}
    </Space>
  );
}

/** Standalone preview modal opened from a QC rule row. */
export function RulePreviewModal({
  rule,
  open,
  onClose,
}: {
  rule: QcRuleVersion | null;
  open: boolean;
  onClose: () => void;
}) {
  return (
    <Modal
      open={open}
      title="پیش‌نمایش عددی قاعده"
      footer={null}
      width={760}
      destroyOnHidden
      onCancel={onClose}
    >
      {rule && <PreviewForm rule={rule} onResult={() => undefined} />}
    </Modal>
  );
}

/**
 * Approval modal (012 T012/T014/T015): the confirm button stays disabled until a
 * successful preview with no domain conflict exists. Messenger role is checked by the
 * caller and again by the server.
 */
export function ApprovalModal({
  rule,
  open,
  onClose,
  onApproved,
}: {
  rule: QcRuleVersion | null;
  open: boolean;
  onClose: () => void;
  onApproved: () => void;
}) {
  const [preview, setPreview] = useState<PreviewResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const conflicts = preview?.conflicts.length ?? 0;
  const canConfirm = Boolean(preview) && conflicts === 0 && !busy && !saving;

  const submit = async () => {
    if (!rule) {
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await qcRuleAction(rule.id, 'approve', { note });
      onApproved();
      onClose();
      setPreview(null);
      setNote('');
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تأیید انجام نشد.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      title="تأیید نسخهٔ قاعدهٔ QC"
      width={820}
      okText="تأیید نهایی"
      cancelText="انصراف"
      okButtonProps={{ disabled: !canConfirm }}
      confirmLoading={saving}
      destroyOnHidden
      onOk={() => void submit()}
      onCancel={() => {
        setPreview(null);
        setError(null);
        onClose();
      }}
    >
      <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
        <Alert
          type="warning"
          showIcon
          title="پیش از تأیید، اثر قاعده را با یک مثال ساختگی ببینید."
          description="تا زمانی که پیش‌نمایش موفق و بدون تعارض نباشد، دکمهٔ تأیید فعال نمی‌شود."
        />
        {rule && <PreviewForm rule={rule} onResult={setPreview} onBusyChange={setBusy} />}
        <label>
          <Text>یادداشت تأیید (اختیاری): </Text>
          <Input.TextArea
            value={note}
            onChange={(event) => setNote(event.target.value)}
            maxLength={500}
            rows={2}
          />
        </label>
        {conflicts > 0 && (
          <Alert type="error" showIcon title="تأیید مسدود است: تعارض قاعده در همین دامنه وجود دارد." />
        )}
        {error && <Alert type="error" showIcon title={error} />}
      </Space>
    </Modal>
  );
}
