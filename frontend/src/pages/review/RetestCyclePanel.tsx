import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Card,
  Descriptions,
  Empty,
  Input,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';

import {
  ApiError,
  closeCycle,
  fetchCycles,
  openCycle,
  recordDilution,
  recordRetestReading,
  requestRetest,
  selectReading,
  type RetestCycle,
} from '../../api/retest';
import { useAuth } from '../../components/AuthContext';
import LatinText from '../../components/LatinText';

const { Text, Title } = Typography;

/**
 * Dilution and retest panel (016). It records a factor, a reason and a chosen
 * reading; it never deletes or rewrites the first reading.
 */
export default function RetestCyclePanel() {
  const { user } = useAuth();
  const canDecide = (user?.capabilities ?? []).includes('results.approve');

  const [sampleId, setSampleId] = useState('');
  const [cycle, setCycle] = useState<RetestCycle | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [element, setElement] = useState('Cu');
  const [baseReadingId, setBaseReadingId] = useState('');
  const [observedValue, setObservedValue] = useState('');
  const [unit, setUnit] = useState('mg/L');
  const [factor, setFactor] = useState('10');
  const [reason, setReason] = useState('');

  const [requestId, setRequestId] = useState('');
  const [readingValue, setReadingValue] = useState('');
  const [deviceLabel, setDeviceLabel] = useState('');

  const [selectedReadingId, setSelectedReadingId] = useState('');
  const [selectionReason, setSelectionReason] = useState('');
  const [closeReason, setCloseReason] = useState('');

  const load = useCallback(async () => {
    const id = Number(sampleId);
    if (!id) {
      setCycle(null);
      return;
    }
    setLoading(true);
    try {
      const cycles = await fetchCycles(id);
      setCycle(cycles.find((row) => row.status === 'open') ?? cycles[0] ?? null);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت چرخه انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, [sampleId]);

  useEffect(() => {
    void load();
  }, [load]);

  const run = async (action: () => Promise<void>, success: string) => {
    setBusy(true);
    setError(null);
    try {
      await action();
      message.success(success);
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'ثبت انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const handleOpen = () =>
    void run(async () => {
      await openCycle(Number(sampleId));
    }, 'چرخه باز شد.');

  const handleDilution = () =>
    void run(async () => {
      if (!cycle) {
        return;
      }
      const entry = await recordDilution({
        cycle_id: cycle.id,
        base_reading_id: Number(baseReadingId),
        element,
        observed_value: observedValue,
        unit,
        dilution_factor: factor,
        reason,
      });
      if (entry.warnings.length > 0) {
        message.warning(entry.warnings[1] ?? entry.warnings[0]);
      }
    }, 'رقیق‌سازی ثبت شد؛ قرائت اولیه تغییر نکرد.');

  const handleRequest = () =>
    void run(async () => {
      if (!cycle) {
        return;
      }
      await requestRetest({
        cycle_id: cycle.id,
        base_reading_id: Number(baseReadingId),
        element,
        reason,
      });
    }, 'درخواست قرائت مجدد ثبت شد.');

  const handleReading = () =>
    void run(async () => {
      await recordRetestReading({
        request_id: Number(requestId),
        value: readingValue,
        unit,
        device_label: deviceLabel,
      });
    }, 'قرائت مجدد ثبت شد.');

  const handleSelect = () =>
    void run(async () => {
      if (!cycle) {
        return;
      }
      const updated = await selectReading({
        cycle_id: cycle.id,
        element,
        selected_reading_id: Number(selectedReadingId),
        reason: selectionReason,
      });
      setCycle(updated);
    }, 'قرائت معتبر انتخاب شد؛ قرائت قبلی «جایگزین» ماند.');

  const handleClose = () =>
    void run(async () => {
      if (!cycle) {
        return;
      }
      await closeCycle(cycle.id, closeReason);
    }, 'چرخه بسته شد.');

  return (
    <Card style={{ marginTop: 16 }}>
      <Title level={5}>چرخهٔ رقیق‌سازی و آزمون تکراری</Title>
      <Text type="secondary">
        قرائت اولیه حفظ می‌شود؛ هر رقیق‌سازی و هر انتخاب قرائت با علت و کاربر ثبت می‌شود.
      </Text>

      <Space wrap style={{ marginTop: 12 }}>
        <Input
          style={{ width: 160 }}
          placeholder="شناسهٔ نمونه"
          value={sampleId}
          onChange={(event) => setSampleId(event.target.value)}
        />
        <Button onClick={() => void load()} loading={loading}>
          دریافت چرخه
        </Button>
        <Button type="primary" disabled={!sampleId || busy} onClick={handleOpen}>
          باز کردن چرخه
        </Button>
      </Space>

      {error ? <Alert style={{ marginTop: 12 }} type="error" showIcon message={error} /> : null}

      {cycle ? (
        <>
          <Descriptions size="small" column={3} style={{ marginTop: 12 }}>
            <Descriptions.Item label="نمونه">
              <LatinText>{cycle.sample.code}</LatinText>
            </Descriptions.Item>
            <Descriptions.Item label="وضعیت">
              <Tag color={cycle.status === 'open' ? 'blue' : 'default'}>
                {cycle.status === 'open' ? 'باز' : 'بسته'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="نسخهٔ روش">
              {cycle.method_version_id ? (
                <LatinText>#{cycle.method_version_id}</LatinText>
              ) : (
                'نامشخص'
              )}
            </Descriptions.Item>
          </Descriptions>

          <Title level={5} style={{ marginTop: 16 }}>
            ثبت رقیق‌سازی
          </Title>
          <Space wrap>
            <Input
              style={{ width: 110 }}
              placeholder="عنصر"
              value={element}
              onChange={(event) => setElement(event.target.value)}
            />
            <Input
              style={{ width: 150 }}
              placeholder="شناسهٔ قرائت اولیه"
              value={baseReadingId}
              onChange={(event) => setBaseReadingId(event.target.value)}
            />
            <Input
              style={{ width: 130 }}
              placeholder="مقدار مشاهده‌شده"
              value={observedValue}
              onChange={(event) => setObservedValue(event.target.value)}
            />
            <Input
              style={{ width: 100 }}
              placeholder="واحد"
              value={unit}
              onChange={(event) => setUnit(event.target.value)}
            />
            <Input
              style={{ width: 120 }}
              placeholder="عامل رقیق‌سازی"
              value={factor}
              onChange={(event) => setFactor(event.target.value)}
            />
            <Input
              style={{ width: 280 }}
              placeholder="علت (اجباری)"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
            />
            <Button disabled={busy || cycle.status !== 'open'} onClick={handleDilution}>
              ثبت رقیق‌سازی
            </Button>
            <Button disabled={busy || cycle.status !== 'open'} onClick={handleRequest}>
              درخواست قرائت مجدد
            </Button>
          </Space>

          <Table
            style={{ marginTop: 12 }}
            size="small"
            rowKey="id"
            pagination={false}
            dataSource={cycle.dilutions}
            locale={{ emptyText: 'رقیق‌سازی ثبت نشده است.' }}
            columns={[
              { title: 'عنصر', dataIndex: 'element', width: 80 },
              { title: 'عامل', dataIndex: 'dilution_factor', width: 110 },
              { title: 'واحد', dataIndex: 'unit', width: 90 },
              { title: 'مقدار', dataIndex: 'observed_value', width: 120 },
              { title: 'علت', dataIndex: 'reason' },
            ]}
          />

          <Title level={5} style={{ marginTop: 16 }}>
            ثبت قرائت مجدد
          </Title>
          <Space wrap>
            <Input
              style={{ width: 170 }}
              placeholder="شناسهٔ درخواست"
              value={requestId}
              onChange={(event) => setRequestId(event.target.value)}
            />
            <Input
              style={{ width: 140 }}
              placeholder="مقدار قرائت"
              value={readingValue}
              onChange={(event) => setReadingValue(event.target.value)}
            />
            <Input
              style={{ width: 180 }}
              placeholder="دستگاه"
              value={deviceLabel}
              onChange={(event) => setDeviceLabel(event.target.value)}
            />
            <Button disabled={busy || cycle.status !== 'open'} onClick={handleReading}>
              ثبت قرائت
            </Button>
          </Space>

          <Title level={5} style={{ marginTop: 16 }}>
            انتخاب قرائت معتبر
          </Title>
          <Space wrap>
            <Input
              style={{ width: 170 }}
              placeholder="شناسهٔ قرائت انتخاب‌شده"
              value={selectedReadingId}
              onChange={(event) => setSelectedReadingId(event.target.value)}
            />
            <Input
              style={{ width: 320 }}
              placeholder="دلیل انتخاب (اجباری)"
              value={selectionReason}
              onChange={(event) => setSelectionReason(event.target.value)}
            />
            <Button
              type="primary"
              disabled={busy || !canDecide || cycle.status !== 'open'}
              onClick={handleSelect}
            >
              انتخاب قرائت
            </Button>
          </Space>
          {!canDecide ? (
            <div style={{ marginTop: 8 }}>
              <Text type="secondary">انتخاب قرائت به نقش مسئول فنی نیاز دارد.</Text>
            </div>
          ) : null}

          <Table
            style={{ marginTop: 12 }}
            size="small"
            rowKey="id"
            pagination={false}
            dataSource={cycle.selections}
            locale={{ emptyText: 'انتخابی ثبت نشده است.' }}
            columns={[
              { title: 'عنصر', dataIndex: 'element', width: 80 },
              { title: 'قرائت انتخاب‌شده', dataIndex: 'selected_reading_id', width: 150 },
              {
                title: 'قرائت جایگزین',
                dataIndex: 'superseded_reading_id',
                width: 140,
                render: (value: number | null) => value ?? '—',
              },
              {
                title: 'وضعیت',
                dataIndex: 'is_active',
                width: 110,
                render: (value: boolean) =>
                  value ? <Tag color="green">فعال</Tag> : <Tag>جایگزین</Tag>,
              },
              { title: 'دلیل', dataIndex: 'reason' },
            ]}
          />

          <Title level={5} style={{ marginTop: 16 }}>
            بستن چرخه
          </Title>
          <Space wrap>
            <Input
              style={{ width: 320 }}
              placeholder="دلیل بستن (اجباری)"
              value={closeReason}
              onChange={(event) => setCloseReason(event.target.value)}
            />
            <Button disabled={busy || cycle.status !== 'open'} onClick={handleClose}>
              بستن چرخه
            </Button>
          </Space>
        </>
      ) : (
        <Empty
          style={{ marginTop: 16 }}
          description="شناسهٔ نمونه را وارد کنید تا چرخهٔ آن دیده شود."
        />
      )}
    </Card>
  );
}
