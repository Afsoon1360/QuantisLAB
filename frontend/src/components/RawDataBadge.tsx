import { Alert, Tag } from 'antd';
import { SafetyCertificateOutlined } from '@ant-design/icons';

/**
 * The single source of the scientific-validity notice (003 FR-003). Every preview view
 * shows it, so no measurement in this slice can be mistaken for an approved result.
 */
export const RAW_DATA_NOTICE =
  'مقدار خام، بدون اعتبار علمی؛ هیچ ارزیابی QC اعمال نشده است.';

interface Props {
  /** `alert` for the page header, `tag` for the strip above a table. */
  mode?: 'alert' | 'tag';
}

export default function RawDataBadge({ mode = 'alert' }: Props) {
  if (mode === 'tag') {
    return (
      <Tag
        color="gold"
        icon={<SafetyCertificateOutlined />}
        style={{ whiteSpace: 'normal', lineHeight: 1.8, paddingBlock: 4 }}
      >
        {RAW_DATA_NOTICE}
      </Tag>
    );
  }
  return <Alert type="warning" showIcon title={RAW_DATA_NOTICE} style={{ marginBottom: 16 }} />;
}
