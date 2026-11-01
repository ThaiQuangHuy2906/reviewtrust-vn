"""Compact Label Studio presentation with canonical machine values."""

from xml.sax.saxutils import quoteattr

from reviewtrust.constants import ASPECTS, POLARITIES


def guided_aspect_config() -> str:
    """Keep review and per-region decisions adjacent without prefilling labels."""
    aspect_names = (
        "Màn hình",
        "Camera",
        "Tính năng",
        "Pin",
        "Hiệu năng",
        "Bộ nhớ",
        "Thiết kế",
        "Giá",
        "Đánh giá chung",
        "Dịch vụ & phụ kiện",
    )
    polarity_names = ("Tích cực", "Trung tính", "Tiêu cực")
    tree = []
    for aspect, name in zip(ASPECTS, aspect_names, strict=True):
        tree.append(f"        <Choice value={quoteattr(name)} alias={quoteattr(aspect)}>")
        for polarity, display in zip(POLARITIES, polarity_names, strict=True):
            tree.append(f"          <Choice value={quoteattr(display)} alias={quoteattr(polarity)}/>")
        tree.append("        </Choice>")
    return (
        """<View className="vt-annotation vt-compact">
  <Style>
    .vt-compact { max-width: 1120px; margin: 0 auto; padding: 16px; color: #15263d;
      background: #f4f7fb; border: 1px solid #e2e8f0; border-radius: 16px;
      font-family: 'Segoe UI', Arial, sans-serif; line-height: 1.6; container-type: inline-size; }
    .vt-compact *, .vt-compact *::before, .vt-compact *::after { box-sizing: border-box; }
    .vt-compact :is(h1,h2,h3,h4,h5,h6) { margin: 0; font-family: inherit; line-height: 1.4; }
    .vt-compact .lsf-richtext__container, .vt-compact .lsf-richtext__line { line-height: 1.6; font-family: inherit; }
    .vt-compact .vt-heading { display: flex; justify-content: space-between; align-items: center;
      gap: 12px; flex-wrap: wrap; padding: 0 2px 12px; }
    .vt-compact .vt-brand :is(h1,h2,h3,h4,h5,h6) { margin: 0; color: #0f766e; font-size: 19px; font-weight: 750; }
    .vt-compact .vt-progress { color: #475569; font-size: 13px; }
    .vt-compact .vt-context { display: grid; grid-template-columns: minmax(0,1.3fr) minmax(0,1fr);
      gap: 14px; padding: 10px 14px; margin-bottom: 12px; background: #eaf0f8;
      border: 1px solid #dce5f1; border-radius: 10px; overflow-wrap: anywhere; }
    .vt-compact .vt-caption :is(h1,h2,h3,h4,h5,h6) { color: #475569; font-size: 11px;
      margin: 0; letter-spacing: .6px; text-transform: uppercase; font-weight: 700; }
    .vt-compact .vt-context .lsf-richtext__container { font-size: 14px; }
    .vt-compact .vt-work { display: grid; grid-template-columns: minmax(0,1.4fr) minmax(260px,1fr);
      align-items: stretch; gap: 12px; }
    .vt-compact .vt-reading, .vt-compact .vt-decisions { min-width: 0; padding: 16px;
      background: #fff; border: 1px solid #dce5f1; border-radius: 12px; }
    .vt-compact .vt-reading { border-top: 3px solid #2563eb; }
    .vt-compact .vt-decisions { border-top: 3px solid #0f766e; }
    .vt-compact .vt-card-heading { display: flex; gap: 10px; align-items: center;
      justify-content: space-between; flex-wrap: wrap; margin-bottom: 12px; }
    .vt-compact .vt-card-title :is(h1,h2,h3,h4,h5,h6) { margin: 0; font-size: 16px; font-weight: 650; }
    .vt-compact .lsf-label { height: auto; min-height: 30px; line-height: 1.5;
      padding: 4px 10px; margin: 0; border-radius: 7px; }
    .vt-compact .vt-review { min-height: 122px; padding: 16px; margin-bottom: 10px;
      border: 1px solid #cbdcf6; border-radius: 9px; background: #f8fbff; }
    .vt-compact .vt-review .lsf-richtext__container,
    .vt-compact .vt-review .lsf-richtext__line { font-size: 21px; line-height: 1.85; }
    .vt-compact .vt-help { color: #475569; font-size: 13px; }
    .vt-compact .vt-empty { padding: 18px 14px; color: #475569; font-size: 14px;
      background: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 9px; }
    .vt-compact .vt-menu { margin: 10px 0; }
    .vt-compact .vt-menu .ant-select { width: 100% !important; min-width: 0; }
    .vt-compact .vt-menu .ant-select-selector { min-height: 44px; border-radius: 8px !important; }
    .vt-compact .ant-select-selection-placeholder, .vt-compact :is(input,textarea)::placeholder { color: #64748b; opacity: 1; }
    .vt-compact .vt-note { margin-top: 12px; }
    .vt-compact .vt-note .lsf-text-area { margin-top: 0 !important; }
    .vt-compact .vt-note .ant-form-item { margin-bottom: 0; }
    .vt-compact .vt-note .ant-input { height: auto; min-height: 40px; padding: 8px 12px;
      font-family: inherit; font-size: 14px; line-height: 1.6; border-radius: 8px; }
    .vt-compact .vt-footer { display: flex; justify-content: space-between; flex-wrap: wrap;
      gap: 8px; margin-top: 10px; color: #475569; font-size: 12px; }
    .vt-compact .vt-footer-key { color: #115e59; }
    .vt-compact :is(button,input,textarea,[tabindex]):focus-visible { outline: 3px solid #2563eb; outline-offset: 3px; }
    @container (max-width: 680px) {
      .vt-compact .vt-work { grid-template-columns: minmax(0,1fr); }
      .vt-compact .vt-context { grid-template-columns: minmax(0,1fr); gap: 8px; }
    }
    @media (max-width: 480px) { .vt-compact { padding: 10px; } }
  </Style>
  <View className="vt-heading">
    <View className="vt-brand"><Header value="VietTrust · Gán nhãn" size="3"/></View>
    <View className="vt-progress"><Text name="flow_hint" value="Đánh dấu → Chọn nhãn → Submit"/></View>
  </View>
  <View className="vt-context">
    <View><View className="vt-caption"><Header value="Sản phẩm" size="5"/></View><Text name="product" value="$product_name"/></View>
    <View><View className="vt-caption"><Header value="Danh mục" size="5"/></View><Text name="category" value="$category"/></View>
  </View>
  <View className="vt-work">
    <View className="vt-reading">
      <View className="vt-card-heading">
        <View className="vt-card-title"><Header value="Bình luận" size="3"/></View>
        <Labels name="evidence" toName="text" choice="single">
          <Label value="Đánh dấu" alias="OPINION" background="#0f766e" selected="true" hotkey="1" hint="Kéo chuột trên đoạn chứa ý kiến"/>
        </Labels>
      </View>
      <View className="vt-review"><Text name="text" value="$review" granularity="symbol"/></View>
      <View className="vt-help"><Text name="span_hint" value="Kéo chuột để chọn ý kiến. Bấm đoạn đã tô để sửa nhãn."/></View>
    </View>
    <View className="vt-decisions">
      <View className="vt-card-title"><Header value="Nhãn của đoạn đang chọn" size="3"/></View>
      <View visibleWhen="no-region-selected" className="vt-empty">
        <Text name="select_hint" value="Bấm vào đoạn đã đánh dấu để chọn nhãn."/>
      </View>
      <View visibleWhen="region-selected" className="vt-menu">
        <Taxonomy name="pairs" toName="text" perRegion="true" leafsOnly="true" showFullPath="true"
          required="true" minWidth="180px" requiredMessage="Hãy chọn khía cạnh và cảm xúc cho đoạn này."
          placeholder="Khía cạnh → Cảm xúc">
"""
        + "\n".join(tree)
        + """
        </Taxonomy>
      </View>
      <View className="vt-help"><Text name="multi_hint" value="Mỗi đoạn có thể có nhiều cặp nhãn."/></View>
    </View>
  </View>
  <View className="vt-note">
    <TextArea name="note" toName="text" placeholder="Ghi chú (tuỳ chọn) · Enter để thêm" rows="1"
      maxSubmissions="1" editable="true" showSubmitButton="false"/>
  </View>
  <View className="vt-footer">
    <View><Text name="empty_hint" value="Không có ý kiến: để trống và Submit."/></View>
    <View className="vt-footer-key"><Text name="key_hint" value="Phím 1: bật / tắt đánh dấu"/></View>
  </View>
</View>
"""
    )
