import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Typography,
  Button,
  Table,
  Modal,
  Form,
  Input,
  InputNumber,
  DatePicker,
  Switch,
  Space,
  Popconfirm,
  Avatar,
  Tag,
  Tooltip,
  Empty,
  Spin,
  message,
} from "antd";
import {
  ArrowLeftOutlined,
  PlusOutlined,
  DeleteOutlined,
  EditOutlined,
  ThunderboltOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import type { ColumnsType } from "antd/es/table";
import type { Channel, ChannelCreateRequest, ChannelUpdateRequest } from "@/types";
import {
  useChannels,
  useCreateChannel,
  useUpdateChannel,
  useDeleteChannel,
  useRunChannelNow,
} from "@/hooks/useChannels";

export default function ChannelsPage() {
  const navigate = useNavigate();
  const { data: channels, isLoading } = useChannels();
  const createMutation = useCreateChannel();
  const updateMutation = useUpdateChannel();
  const deleteMutation = useDeleteChannel();
  const runMutation = useRunChannelNow();

  const [addOpen, setAddOpen] = useState(false);
  const [editChannel, setEditChannel] = useState<Channel | null>(null);
  const [addForm] = Form.useForm<ChannelCreateRequest>();
  const [editForm] = Form.useForm<ChannelUpdateRequest>();

  // 채널 등록
  const handleAdd = async () => {
    try {
      const values = await addForm.validateFields();
      const payload: ChannelCreateRequest = {
        url: values.url,
        check_interval_minutes: values.check_interval_minutes,
        start_at: values.start_at
          ? dayjs(values.start_at).toISOString()
          : new Date().toISOString(),
        collect_since: values.collect_since
          ? dayjs(values.collect_since).toISOString()
          : null,
      };
      await createMutation.mutateAsync(payload);
      message.success("채널이 등록되었습니다.");
      addForm.resetFields();
      setAddOpen(false);
    } catch (e: unknown) {
      if (e && typeof e === "object" && "errorFields" in e) return; // validation error
      message.error("채널 등록에 실패했습니다.");
    }
  };

  // 채널 수정
  const handleEdit = async () => {
    if (!editChannel) return;
    try {
      const values = await editForm.validateFields();
      const data: import("@/types").ChannelUpdateRequest = {
        check_interval_minutes: values.check_interval_minutes,
        is_active: values.is_active,
      };
      if (values.collect_since) {
        data.collect_since = dayjs(values.collect_since).toISOString();
      } else {
        data.clear_collect_since = true;
      }
      await updateMutation.mutateAsync({ id: editChannel.id, data });
      message.success("채널 설정이 업데이트되었습니다.");
      setEditChannel(null);
    } catch (e: unknown) {
      if (e && typeof e === "object" && "errorFields" in e) return;
      message.error("채널 수정에 실패했습니다.");
    }
  };

  // 채널 삭제
  const handleDelete = async (id: number) => {
    try {
      await deleteMutation.mutateAsync(id);
      message.success("채널이 삭제되었습니다.");
    } catch {
      message.error("채널 삭제에 실패했습니다.");
    }
  };

  const openEdit = (channel: Channel) => {
    setEditChannel(channel);
    editForm.setFieldsValue({
      check_interval_minutes: channel.check_interval_minutes,
      is_active: channel.is_active,
      collect_since: channel.collect_since ? dayjs(channel.collect_since) : null,
    });
  };

  const columns: ColumnsType<Channel> = [
    {
      title: "채널",
      key: "channel",
      render: (_, record) => (
        <Space
          style={{ cursor: "pointer" }}
          onClick={() => navigate(`/channels/${record.id}`)}
        >
          {record.thumbnail ? (
            <Avatar src={record.thumbnail} size={40} />
          ) : (
            <Avatar size={40}>{record.name?.[0] ?? "?"}</Avatar>
          )}
          <div>
            <Typography.Link style={{ fontWeight: 600 }}>
              {record.name ?? record.channel_id}
            </Typography.Link>
            <div>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                {record.channel_id}
              </Typography.Text>
            </div>
          </div>
        </Space>
      ),
    },
    {
      title: "수집 주기",
      dataIndex: "check_interval_minutes",
      key: "interval",
      width: 100,
      render: (v: number) => `${v}분`,
    },
    {
      title: "수집 기준일",
      dataIndex: "collect_since",
      key: "collect_since",
      width: 120,
      render: (v: string | null) =>
        v ? (
          <Tooltip title={`${dayjs(v).format("YYYY-MM-DD")} 이후 업로드 영상만 수집`}>
            <Tag color="orange">{dayjs(v).format("YY-MM-DD")} 이후</Tag>
          </Tooltip>
        ) : (
          <Tag color="default">전체</Tag>
        ),
    },
    {
      title: "마지막 확인",
      dataIndex: "last_checked_at",
      key: "last_checked",
      width: 160,
      render: (v: string | null) =>
        v ? dayjs(v).format("YYYY-MM-DD HH:mm") : "-",
    },
    {
      title: "다음 확인",
      dataIndex: "next_check_at",
      key: "next_check",
      width: 160,
      render: (v: string | null) =>
        v ? (
          <Tooltip title={dayjs(v).format("YYYY-MM-DD HH:mm:ss")}>
            {dayjs(v).format("MM-DD HH:mm")}
          </Tooltip>
        ) : "-",
    },
    {
      title: "상태",
      dataIndex: "is_active",
      key: "status",
      width: 80,
      render: (v: boolean) =>
        v ? <Tag color="green">활성</Tag> : <Tag color="default">비활성</Tag>,
    },
    {
      title: "관리",
      key: "actions",
      width: 130,
      render: (_, record) => (
        <Space>
          <Tooltip title={record.is_active ? "즉시 분석 실행" : "비활성 채널은 실행 불가"}>
            <Popconfirm
              title="즉시 분석 실행"
              description="채널의 최신 영상을 지금 바로 수집·분석합니다."
              onConfirm={async () => {
                try {
                  const res = await runMutation.mutateAsync(record.id);
                  message.success(res.message);
                } catch {
                  message.error("분석 실행에 실패했습니다.");
                }
              }}
              okText="실행"
              cancelText="취소"
              disabled={!record.is_active}
            >
              <Button
                icon={<ThunderboltOutlined />}
                size="small"
                type="text"
                disabled={!record.is_active}
                loading={runMutation.isPending && runMutation.variables === record.id}
              />
            </Popconfirm>
          </Tooltip>
          <Tooltip title="설정">
            <Button
              icon={<EditOutlined />}
              size="small"
              type="text"
              onClick={() => openEdit(record)}
            />
          </Tooltip>
          <Popconfirm
            title="채널을 삭제하시겠습니까?"
            description="등록된 채널 정보가 삭제됩니다."
            onConfirm={() => handleDelete(record.id)}
            okText="삭제"
            cancelText="취소"
            okButtonProps={{ danger: true }}
          >
            <Tooltip title="삭제">
              <Button
                icon={<DeleteOutlined />}
                size="small"
                type="text"
                danger
                loading={deleteMutation.isPending}
              />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "16px" }}>
      <div style={{ marginBottom: 16 }}>
        <Link to="/">
          <Button icon={<ArrowLeftOutlined />} type="text">
            홈으로
          </Button>
        </Link>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <Typography.Title level={3} style={{ margin: 0 }}>
          채널 관리
        </Typography.Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setAddOpen(true)}
        >
          채널 등록
        </Button>
      </div>

      {isLoading ? (
        <div style={{ textAlign: "center", padding: "40px 0" }}>
          <Spin size="large" />
        </div>
      ) : channels?.length === 0 ? (
        <Empty
          description="등록된 채널이 없습니다."
          style={{ padding: "60px 0" }}
        >
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setAddOpen(true)}>
            첫 채널 등록하기
          </Button>
        </Empty>
      ) : (
        <Table
          dataSource={channels}
          columns={columns}
          rowKey="id"
          pagination={false}
          size="middle"
        />
      )}

      {/* 채널 등록 모달 */}
      <Modal
        title="채널 등록"
        open={addOpen}
        onOk={handleAdd}
        onCancel={() => { setAddOpen(false); addForm.resetFields(); }}
        okText="등록"
        cancelText="취소"
        confirmLoading={createMutation.isPending}
      >
        <Form form={addForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item
            name="url"
            label="채널 URL"
            rules={[
              { required: true, message: "YouTube 채널 URL을 입력하세요." },
              { type: "url", message: "올바른 URL 형식으로 입력하세요." },
            ]}
          >
            <Input placeholder="https://www.youtube.com/@channelname" />
          </Form.Item>
          <Form.Item
            name="check_interval_minutes"
            label="수집 주기 (분)"
            initialValue={60}
            rules={[{ required: true, message: "수집 주기를 입력하세요." }]}
          >
            <InputNumber min={10} max={1440} style={{ width: "100%" }} addonAfter="분" />
          </Form.Item>
          <Form.Item
            name="collect_since"
            label="수집 기준일"
            tooltip="이 날짜 이후 업로드된 영상만 요약합니다. 비워두면 최신 영상 10개를 날짜 제한 없이 수집합니다."
          >
            <DatePicker
              format="YYYY-MM-DD"
              style={{ width: "100%" }}
              placeholder="제한 없음 (전체)"
            />
          </Form.Item>
          <Form.Item
            name="start_at"
            label="수집 시작 시각"
            tooltip="비워두면 즉시 시작합니다."
          >
            <DatePicker
              showTime
              format="YYYY-MM-DD HH:mm"
              style={{ width: "100%" }}
              placeholder="즉시 시작"
            />
          </Form.Item>
        </Form>
      </Modal>

      {/* 채널 수정 모달 */}
      <Modal
        title={`채널 설정 — ${editChannel?.name ?? editChannel?.channel_id}`}
        open={!!editChannel}
        onOk={handleEdit}
        onCancel={() => setEditChannel(null)}
        okText="저장"
        cancelText="취소"
        confirmLoading={updateMutation.isPending}
      >
        <Form form={editForm} layout="vertical" style={{ marginTop: 16 }}>
          <Form.Item
            name="check_interval_minutes"
            label="수집 주기 (분)"
            rules={[{ required: true, message: "수집 주기를 입력하세요." }]}
          >
            <InputNumber min={10} max={1440} style={{ width: "100%" }} addonAfter="분" />
          </Form.Item>
          <Form.Item
            name="collect_since"
            label="수집 기준일"
            tooltip="이 날짜 이후 업로드된 영상만 요약합니다. 비워두면 날짜 제한 없이 수집합니다."
          >
            <DatePicker
              format="YYYY-MM-DD"
              style={{ width: "100%" }}
              placeholder="제한 없음 (전체)"
            />
          </Form.Item>
          <Form.Item name="is_active" label="활성화" valuePropName="checked">
            <Switch checkedChildren="활성" unCheckedChildren="비활성" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
