import { useState } from 'react';
import { Alert, Button, Modal, Space, Typography } from 'antd';
import { PrinterOutlined } from '@ant-design/icons';

import { labelUrl } from '../../api/deviceList';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

interface Props {
  open: boolean;
  sampleId: number;
  code: string;
  onClose: () => void;
}

/**
 * Printable label (018 FR-005). The SVG, including its QR, comes from the server and is
 * built locally with no external request; printing opens the same image in a new tab.
 */
export default function LabelPreview({ open, sampleId, code, onClose }: Props) {
  const [failed, setFailed] = useState(false);
  const url = labelUrl(sampleId);

  return (
    <Modal
      open={open}
      title="برچسب نمونه"
      onCancel={onClose}
      destroyOnHidden
      footer={
        <Space>
          <Button onClick={onClose}>بستن</Button>
          <Button
            type="primary"
            icon={<PrinterOutlined />}
            onClick={() => window.open(url, '_blank', 'noopener')}
          >
            چاپ
          </Button>
        </Space>
      }
    >
      <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
        <Text type="secondary">
          برچسب شامل کد پذیرش، پروژه و کد QR است؛ همه محلی ساخته می‌شوند.
        </Text>
        {failed ? (
          <Alert type="error" showIcon title="نمایش برچسب انجام نشد؛ دوباره تلاش کنید." />
        ) : (
          <img
            src={url}
            alt={`برچسب ${code}`}
            width={320}
            height={420}
            onError={() => setFailed(true)}
            style={{ border: '1px solid #E5E7EB', borderRadius: 8, background: '#FFFFFF' }}
          />
        )}
        <Text>
          کد: <LatinText>{code}</LatinText>
        </Text>
      </Space>
    </Modal>
  );
}
