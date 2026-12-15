import { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Button,
  Form,
  Input,
  Modal,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd';
import type { TableProps } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';

import {
  ApiError,
  ROLE_OPTIONS,
  changeUserRole,
  fetchUsers,
  type AccountUser,
} from '../../api/accounts';
import LatinText from '../../components/LatinText';

const { Text } = Typography;

interface RoleAction {
  user: AccountUser;
  role: string;
  action: 'grant' | 'revoke';
}

/** Admin page for users and the four fixed access groups (025, spec §11). */
export default function UsersPage() {
  const [users, setUsers] = useState<AccountUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState<RoleAction | null>(null);
  const [busy, setBusy] = useState(false);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchUsers();
      setUsers(data.users);
      setError(null);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'دریافت فهرست کاربران انجام نشد.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const submit = async () => {
    if (!pending) {
      return;
    }
    const values = await form.validateFields();
    setBusy(true);
    setError(null);
    try {
      await changeUserRole(pending.user.id, {
        role: pending.role,
        action: pending.action,
        reason: values.reason,
      });
      message.success('نقش کاربر به‌روز شد.');
      setPending(null);
      form.resetFields();
      await load();
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'تغییر نقش انجام نشد.');
    } finally {
      setBusy(false);
    }
  };

  const columns: TableProps<AccountUser>['columns'] = [
    {
      title: 'نام کاربری',
      dataIndex: 'username',
      width: 180,
      render: (value: string) => <LatinText>{value}</LatinText>,
    },
    {
      title: 'نقش‌ها',
      width: 320,
      render: (_, row) =>
        row.roles.length ? (
          <Space wrap size={4}>
            {row.role_labels.map((label, index) => (
              <Tag key={row.roles[index]} color="blue">
                {label}
              </Tag>
            ))}
          </Space>
        ) : (
          <Text type="secondary">بدون نقش</Text>
        ),
    },
    {
      title: 'وضعیت',
      width: 110,
      render: (_, row) =>
        row.is_active ? <Tag color="green">فعال</Tag> : <Tag color="red">غیرفعال</Tag>,
    },
    {
      title: 'اعطا / سلب نقش',
      width: 360,
      render: (_, row) => (
        <Space wrap size={4}>
          {ROLE_OPTIONS.map((option) =>
            row.roles.includes(option.value) ? (
              <Button
                key={`revoke-${option.value}`}
                size="small"
                danger
                onClick={() =>
                  setPending({ user: row, role: option.value, action: 'revoke' })
                }
              >
                سلب {option.label}
              </Button>
            ) : (
              <Button
                key={`grant-${option.value}`}
                size="small"
                onClick={() =>
                  setPending({ user: row, role: option.value, action: 'grant' })
                }
              >
                دادن {option.label}
              </Button>
            ),
          )}
        </Space>
      ),
    },
  ];

  return (
    <Space orientation="vertical" size="middle" style={{ width: '100%' }}>
      <Space style={{ justifyContent: 'space-between', width: '100%' }} wrap>
        <div>
          <Typography.Title level={4} style={{ marginBottom: 0 }}>
            کاربران و نقش‌ها
          </Typography.Title>
          <Text type="secondary">
            تغییر نقش با دلیل ثبت می‌شود؛ اصل چشم دوم و آخرین مدیر در سرور کنترل می‌شوند.
          </Text>
        </div>
        <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
          تازه‌سازی
        </Button>
      </Space>

      {error ? <Alert type="error" showIcon closable title={error} onClose={() => setError(null)} /> : null}

      <Table<AccountUser>
        size="small"
        bordered
        rowKey="id"
        loading={loading}
        columns={columns}
        dataSource={users}
        scroll={{ x: 1100 }}
        pagination={users.length > 20 ? { pageSize: 20 } : false}
      />

      <Modal
        open={pending !== null}
        title={
          pending
            ? `${pending.action === 'grant' ? 'اعطای' : 'سلب'} نقش ${pending.user.username}`
            : ''
        }
        okText="ثبت تغییر"
        cancelText="انصراف"
        confirmLoading={busy}
        onOk={() => void submit()}
        onCancel={() => {
          setPending(null);
          form.resetFields();
        }}
        destroyOnHidden
      >
        <Form form={form} layout="vertical" onFinish={() => void submit()}>
          <Form.Item
            name="reason"
            label="دلیل تغییر"
            rules={[{ required: true, message: 'دلیل اجباری است.' }]}
          >
            <Input.TextArea rows={2} maxLength={500} />
          </Form.Item>
        </Form>
      </Modal>
    </Space>
  );
}
