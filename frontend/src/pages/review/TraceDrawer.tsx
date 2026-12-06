import { useState } from 'react';
import { Alert, Button, Descriptions, Divider, Drawer, Table, Tag, Typography } from 'antd';
import type { TableProps } from 'antd';

import LatinText from '../../components/LatinText';
import type { RunResultRow, ReviewConversion, ReviewTraceStep } from '../../api/results';
import { formatDateTime } from '../../utils/format';

const { Text, Title } = Typography;

const CONVERSION_COLUMNS: TableProps<ReviewConversion>['columns'] = [
  { title: 'تبدیل', dataIndex: 'conversion_label', key: 'conversion_label' },
  { title: 'وضعیت', dataIndex: 'status_label', key: 'status_label' },
  {
    title: 'قاعده',
    key: 'rule',
    render: (_, row) => (
      <LatinText>
        {row.rule_set_code ? `${row.rule_set_code} v${row.rule_version ?? '—'}` : '—'}
      </LatinText>
    ),
  },
  {
    title: 'ورودی',
    dataIndex: 'input_value',
    key: 'input_value',
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'ضریب',
    dataIndex: 'factor',
    key: 'factor',
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'خروجی',
    dataIndex: 'output_value',
    key: 'output_value',
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  { title: 'دلیل', dataIndex: 'reason', key: 'reason', render: (value: string) => value || '—' },
];

const TRACE_COLUMNS: TableProps<ReviewTraceStep>['columns'] = [
  { title: 'گام', dataIndex: 'step_no', key: 'step_no', width: 60 },
  { title: 'عنوان', dataIndex: 'label', key: 'label' },
  {
    title: 'ورودی',
    dataIndex: 'input_value',
    key: 'input_value',
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
  {
    title: 'خروجی',
    dataIndex: 'output_value',
    key: 'output_value',
    render: (value: string | null) => (value ? <LatinText>{value}</LatinText> : '—'),
  },
];

/**
 * Calculation details of one result (013 US2).
 *
 * The drawer only renders the trace stored with the result; nothing is recalculated in
 * the browser, so the reviewer sees the same chain the server wrote.
 */
export default function TraceDrawer({
  row,
  onClose,
}: {
  row: RunResultRow | null;
  onClose: () => void;
}) {
  const [showDetail, setShowDetail] = useState(false);

  return (
    <Drawer
      title={row ? `جزئیات محاسبهٔ ${row.element} / ${row.sample_id}` : 'جزئیات محاسبه'}
      width={640}
      open={row !== null}
      onClose={() => {
        setShowDetail(false);
        onClose();
      }}
      destroyOnHidden
    >
      {row ? (
        <div dir="rtl">
          <Descriptions size="small" column={1} bordered>
            <Descriptions.Item label="فایل مبدأ">
              <LatinText>{row.source.file_name}</LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="اثر انگشت فایل (SHA-256)">
              <LatinText>{row.source.sha256}</LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="شیت / سلول">
              <LatinText>
                {row.source.sheet} / {row.source.cell}
              </LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="عنوان ستون فعال">
              <LatinText>{row.source.active_header}</LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="قرائت خام">
              <LatinText>{row.raw_text || '—'}</LatinText>
              {row.value_state !== 'numeric' ? (
                <Tag color="orange" style={{ marginInlineStart: 8 }}>
                  وضعیت مقدار: {row.value_state}
                </Tag>
              ) : null}
            </Descriptions.Item>
            <Descriptions.Item label="نسخهٔ روش">
              <LatinText>
                {row.method.method_code} v{row.method.version_number}
              </LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="حالت اجرا">{row.execution_mode_label}</Descriptions.Item>
            <Descriptions.Item label="ارزیابی QC">
              {row.qc.label}
              {row.qc.qc_kind_label ? ` — ${row.qc.qc_kind_label}` : ''}
            </Descriptions.Item>
            <Descriptions.Item label="مقدار پیشنهادی">
              {row.proposed_value ? (
                <>
                  <LatinText>{row.proposed_value}</LatinText> <Text type="secondary">{row.unit}</Text>
                  <Tag color="blue" style={{ marginInlineStart: 8 }}>
                    پیشنهاد، نه مقدار رسمی
                  </Tag>
                </>
              ) : (
                '—'
              )}
            </Descriptions.Item>
            <Descriptions.Item label="مقدار رسمی">
              {row.official_value ? (
                <>
                  <LatinText>{row.official_value}</LatinText> <Text type="secondary">{row.unit}</Text>
                </>
              ) : (
                '—'
              )}
            </Descriptions.Item>
            <Descriptions.Item label="نسخهٔ بازبینی">
              {row.review.version_no ? (
                <>
                  <LatinText>v{row.review.version_no}</LatinText> — {row.review.status_label}
                  {row.review.approved_at ? ` (${formatDateTime(row.review.approved_at)})` : ''}
                </>
              ) : (
                'بدون نسخه'
              )}
            </Descriptions.Item>
          </Descriptions>

          <Divider />
          <Title level={5}>تبدیل‌های ثبت‌شده</Title>
          <Table
            size="small"
            rowKey={(item) => `${item.conversion}-${item.rule ?? 'none'}`}
            columns={CONVERSION_COLUMNS}
            dataSource={row.conversions}
            pagination={false}
            locale={{ emptyText: 'تبدیلی ثبت نشده است.' }}
            scroll={{ x: 'max-content' }}
          />

          <Divider />
          <Title level={5}>زنجیرهٔ محاسبه (ذخیره‌شده در سرور)</Title>
          <Table
            size="small"
            rowKey="step_no"
            columns={TRACE_COLUMNS}
            dataSource={row.trace}
            pagination={false}
            locale={{ emptyText: 'برای این نتیجه گامی ثبت نشده است.' }}
            expandable={{
              expandedRowRender: (step) => (
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                  {JSON.stringify(step.detail, null, 2)}
                </pre>
              ),
              expandedRowKeys: showDetail ? row.trace.map((step) => step.step_no) : [],
              onExpand: () => setShowDetail((value) => !value),
            }}
          />

          <Alert
            style={{ marginTop: 16 }}
            type="info"
            showIcon
            message="این جزئیات از رکورد ذخیره‌شده خوانده می‌شود و در مرورگر دوباره محاسبه نمی‌شود."
          />
          <Button style={{ marginTop: 12 }} onClick={onClose}>
            بستن
          </Button>
        </div>
      ) : null}
    </Drawer>
  );
}
