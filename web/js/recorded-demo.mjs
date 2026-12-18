// Recorded from a real local M4 + I2 run (release-2-final-20261211) on team-authored demo reviews.
// Zero raw dataset rows, zero PII. Used as explicit RECORDED EXECUTION fallback in /explore.html.

export const RECORDED_DEMO = Object.freeze({
  "capturedFrom": "models/bundles/release-2-final-20261211 (local real M4 + I2 CPU run on team-authored demo reviews)",
  "demoProductPayload": {
    "product": {
      "name": "Điện thoại SmartX Pro 5G (256GB, Pin 5500mAh)",
      "category": "Điện Thoai - Máy Tính",
      "description": "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS, chip xử lý 8 nhân tối ưu đa nhiệm."
    },
    "reviews": [
      {
        "review_id": "r1",
        "text": "Pin trâu thật sự, dùng cả ngày lướt web và xem video tối về vẫn còn hơn 30% pin, sạc nhanh rất tiện."
      },
      {
        "review_id": "r2",
        "text": "Màn hình AMOLED sáng đẹp, cuộn 120Hz mượt mắt, pin dùng thoải mái từ sáng tới tối không phải sạc giữa chừng."
      },
      {
        "review_id": "r3",
        "text": "Chơi game nặng máy nóng ran và giật lag rất khó chịu, camera chụp đêm mờ nhòe nhiều nhiễu."
      },
      {
        "review_id": "r4",
        "text": "Máy chơi game hay bị nóng và tụt khung hình giật lag, chụp ảnh ban đêm khá mờ kém chi tiết."
      },
      {
        "review_id": "r5",
        "text": "Pin ổn áp, dùng văn phòng hai ngày mới phải cắm sạc, giá tầm trung như vậy là hợp lý."
      },
      {
        "review_id": "r6",
        "text": "Shop đóng gói cực kỳ cẩn thận, giao hàng siêu nhanh trong 1 ngày, nhân viên tư vấn rất nhiệt tình!"
      },
      {
        "review_id": "r7",
        "text": "Shop giao hàng rất nhanh, đóng gói chống sốc kỹ lưỡng, chăm sóc khách hàng chu đáo lắm ạ!"
      },
      {
        "review_id": "r8",
        "text": "Okok nhận hàng 5 sao lấy xu shopee nha 😍😍😍😍😍 asdfghjkl"
      },
      {
        "review_id": "r9",
        "text": "Điện thoại thông minh màn hình AMOLED 6.7 inch 120Hz, pin 5500mAh sạc nhanh 67W, camera chính 108MP chống rung quang học OIS."
      },
      {
        "review_id": "r10",
        "text": "Máy in in rất rõ nét, kết nối wifi nhanh, khay giấy chắc chắn không bị kẹt mực."
      },
      {
        "review_id": "r11",
        "text": "Màn hình hiển thị màu đẹp nhưng loa ngoài hơi nhỏ nếu ngồi quán cà phê đông người."
      },
      {
        "review_id": "r12",
        "text": "Hàng dùng tạm ổn, giao nhanh, tạm cho 4 sao thôi chứ chưa thấy nổi bật lắm."
      }
    ]
  },
  "recordedProductReport": {
    "request_id": "22dbf4b0-3a99-4e43-bbc2-63f265f3a7be",
    "bundle_id": "0063c4380092",
    "versions": {
      "guard_model_id": "M4",
      "inference_mode": "review_only",
      "insight_model_id": "I2",
      "routing": "routing_v1",
      "relevance": "relevance_v1",
      "relevance_mode": "display_only",
      "aggregation": "aggregate_v1",
      "m_min": 2
    },
    "product": {
      "name": "Điện thoại SmartX Pro 5G (256GB, Pin 5500mAh)",
      "category": "Điện Thoai - Máy Tính"
    },
    "counts": {
      "submitted": 12,
      "valid": 12,
      "product": 8,
      "service": 2,
      "flagged": 2,
      "uncertain": 0,
      "context_mismatch": 0,
      "no_aspect_evidence": 0
    },
    "guard_classes": {
      "NO-SPAM": 8,
      "SPAM-1": 0,
      "SPAM-2": 2,
      "SPAM-3": 2
    },
    "strengths": [
      {
        "aspect": "SCREEN",
        "aspect_vi": "Màn hình",
        "polarity": "POSITIVE",
        "count": 3,
        "support": 3,
        "mixed": false,
        "warnings": [
          "LOW_SUPPORT"
        ],
        "evidence": [
          {
            "review_id": "r2",
            "clause": "Màn hình AMOLED sáng đẹp,",
            "score": 0.9703355431556702
          },
          {
            "review_id": "r10",
            "clause": "Máy in in rất rõ nét,",
            "score": 0.8841539621353149
          },
          {
            "review_id": "r11",
            "clause": "Màn hình hiển thị màu đẹp",
            "score": 0.8216429352760315
          }
        ]
      },
      {
        "aspect": "BATTERY",
        "aspect_vi": "Pin",
        "polarity": "POSITIVE",
        "count": 3,
        "support": 3,
        "mixed": false,
        "warnings": [
          "LOW_SUPPORT"
        ],
        "evidence": [
          {
            "review_id": "r1",
            "clause": "sạc nhanh rất tiện.",
            "score": 0.9859220385551453
          },
          {
            "review_id": "r5",
            "clause": "Pin ổn áp,",
            "score": 0.9612764716148376
          },
          {
            "review_id": "r2",
            "clause": "pin dùng thoải mái từ sáng tới tối không phải sạc giữa chừng.",
            "score": 0.9583126306533813
          }
        ]
      }
    ],
    "weaknesses": [
      {
        "aspect": "CAMERA",
        "aspect_vi": "Camera",
        "polarity": "NEGATIVE",
        "count": 2,
        "support": 2,
        "mixed": false,
        "warnings": [
          "LOW_SUPPORT"
        ],
        "evidence": [
          {
            "review_id": "r4",
            "clause": "chụp ảnh ban đêm khá mờ kém chi tiết.",
            "score": 0.9656040668487549
          },
          {
            "review_id": "r3",
            "clause": "camera chụp đêm mờ nhòe nhiều nhiễu.",
            "score": 0.9250028133392334
          }
        ]
      },
      {
        "aspect": "PERFORMANCE",
        "aspect_vi": "Hiệu năng",
        "polarity": "NEGATIVE",
        "count": 2,
        "support": 3,
        "mixed": false,
        "warnings": [
          "LOW_SUPPORT"
        ],
        "evidence": [
          {
            "review_id": "r4",
            "clause": "Máy chơi game hay bị nóng và tụt khung hình giật lag,",
            "score": 0.9457683563232422
          },
          {
            "review_id": "r3",
            "clause": "Chơi game nặng máy nóng ran và giật lag rất khó chịu,",
            "score": 0.9194567799568176
          }
        ]
      }
    ],
    "aspects": [
      {
        "aspect": "SCREEN",
        "aspect_vi": "Màn hình",
        "positive": 3,
        "neutral": 0,
        "negative": 0,
        "support": 3
      },
      {
        "aspect": "CAMERA",
        "aspect_vi": "Camera",
        "positive": 0,
        "neutral": 0,
        "negative": 2,
        "support": 2
      },
      {
        "aspect": "FEATURES",
        "aspect_vi": "Tính năng",
        "positive": 1,
        "neutral": 0,
        "negative": 1,
        "support": 2
      },
      {
        "aspect": "BATTERY",
        "aspect_vi": "Pin",
        "positive": 3,
        "neutral": 0,
        "negative": 0,
        "support": 3
      },
      {
        "aspect": "PERFORMANCE",
        "aspect_vi": "Hiệu năng",
        "positive": 1,
        "neutral": 0,
        "negative": 2,
        "support": 3
      },
      {
        "aspect": "DESIGN",
        "aspect_vi": "Thiết kế",
        "positive": 1,
        "neutral": 0,
        "negative": 0,
        "support": 1
      },
      {
        "aspect": "PRICE",
        "aspect_vi": "Giá",
        "positive": 1,
        "neutral": 0,
        "negative": 0,
        "support": 1
      },
      {
        "aspect": "GENERAL",
        "aspect_vi": "Đánh giá chung",
        "positive": 0,
        "neutral": 1,
        "negative": 0,
        "support": 1
      }
    ],
    "service": {
      "reviews": 2,
      "ser_acc_positive": 2,
      "ser_acc_negative": 0,
      "strengths": [
        {
          "aspect": "SER&ACC",
          "aspect_vi": "Dịch vụ & phụ kiện",
          "polarity": "POSITIVE",
          "count": 2,
          "support": 2,
          "mixed": false,
          "warnings": [
            "LOW_SUPPORT"
          ],
          "evidence": [
            {
              "review_id": "r7",
              "clause": "Shop giao hàng rất nhanh,",
              "score": 0.9756280183792114
            },
            {
              "review_id": "r6",
              "clause": "nhân viên tư vấn rất nhiệt tình!",
              "score": 0.9754806756973267
            }
          ]
        }
      ],
      "weaknesses": []
    },
    "reviews": [
      {
        "review_id": "r1",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.02018379904567147,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "sạc nhanh rất tiện."
        },
        "pairs": [
          {
            "pair": "BATTERY#POSITIVE",
            "score": 0.9859220385551453,
            "clause": "sạc nhanh rất tiện."
          }
        ]
      },
      {
        "review_id": "r2",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.025562614584829446,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "Màn hình AMOLED sáng đẹp,"
        },
        "pairs": [
          {
            "pair": "SCREEN#POSITIVE",
            "score": 0.9703355431556702,
            "clause": "Màn hình AMOLED sáng đẹp,"
          },
          {
            "pair": "BATTERY#POSITIVE",
            "score": 0.9583126306533813,
            "clause": "pin dùng thoải mái từ sáng tới tối không phải sạc giữa chừng."
          },
          {
            "pair": "PERFORMANCE#POSITIVE",
            "score": 0.5462871789932251,
            "clause": "cuộn 120Hz mượt mắt,"
          }
        ]
      },
      {
        "review_id": "r3",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.024270092968716295,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "camera chụp đêm mờ nhòe nhiều nhiễu."
        },
        "pairs": [
          {
            "pair": "CAMERA#NEGATIVE",
            "score": 0.9250028133392334,
            "clause": "camera chụp đêm mờ nhòe nhiều nhiễu."
          },
          {
            "pair": "PERFORMANCE#NEGATIVE",
            "score": 0.9194567799568176,
            "clause": "Chơi game nặng máy nóng ran và giật lag rất khó chịu,"
          }
        ]
      },
      {
        "review_id": "r4",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.02533166456264946,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "chụp ảnh ban đêm khá mờ kém chi tiết."
        },
        "pairs": [
          {
            "pair": "CAMERA#NEGATIVE",
            "score": 0.9656040668487549,
            "clause": "chụp ảnh ban đêm khá mờ kém chi tiết."
          },
          {
            "pair": "PERFORMANCE#NEGATIVE",
            "score": 0.9457683563232422,
            "clause": "Máy chơi game hay bị nóng và tụt khung hình giật lag,"
          }
        ]
      },
      {
        "review_id": "r5",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.020964352899905947,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "Pin ổn áp,"
        },
        "pairs": [
          {
            "pair": "BATTERY#POSITIVE",
            "score": 0.9612764716148376,
            "clause": "Pin ổn áp,"
          },
          {
            "pair": "PRICE#POSITIVE",
            "score": 0.5331112146377563,
            "clause": "giá tầm trung như vậy là hợp lý."
          }
        ]
      },
      {
        "review_id": "r6",
        "bucket": "service",
        "label": "SPAM-2",
        "decision_state": "SPAM_TOP",
        "spam_probability": 0.9093457030312381,
        "match": null,
        "pairs": [
          {
            "pair": "SER&ACC#POSITIVE",
            "score": 0.9754806756973267,
            "clause": "nhân viên tư vấn rất nhiệt tình!"
          }
        ]
      },
      {
        "review_id": "r7",
        "bucket": "service",
        "label": "SPAM-2",
        "decision_state": "SPAM_TOP",
        "spam_probability": 0.9094489274831118,
        "match": null,
        "pairs": [
          {
            "pair": "SER&ACC#POSITIVE",
            "score": 0.9756280183792114,
            "clause": "Shop giao hàng rất nhanh,"
          }
        ]
      },
      {
        "review_id": "r8",
        "bucket": "flagged",
        "label": "SPAM-3",
        "decision_state": "SPAM_TOP",
        "spam_probability": 0.9915625578635933,
        "match": null,
        "pairs": []
      },
      {
        "review_id": "r9",
        "bucket": "flagged",
        "label": "SPAM-3",
        "decision_state": "SPAM_TOP",
        "spam_probability": 0.8301960145922662,
        "match": null,
        "pairs": []
      },
      {
        "review_id": "r10",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.023002491280904147,
        "match": {
          "status": "MISMATCH",
          "reason": "OTHER_PRODUCT_TYPE",
          "evidence": "máy in"
        },
        "pairs": [
          {
            "pair": "SCREEN#POSITIVE",
            "score": 0.8841539621353149,
            "clause": "Máy in in rất rõ nét,"
          },
          {
            "pair": "FEATURES#POSITIVE",
            "score": 0.9532495141029358,
            "clause": "kết nối wifi nhanh,"
          },
          {
            "pair": "DESIGN#POSITIVE",
            "score": 0.5248202681541443,
            "clause": "khay giấy chắc chắn không bị kẹt mực."
          }
        ]
      },
      {
        "review_id": "r11",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.021374026450075023,
        "match": {
          "status": "MATCH",
          "reason": "COMPATIBLE_ASPECT",
          "evidence": "Màn hình hiển thị màu đẹp"
        },
        "pairs": [
          {
            "pair": "SCREEN#POSITIVE",
            "score": 0.8216429352760315,
            "clause": "Màn hình hiển thị màu đẹp"
          },
          {
            "pair": "FEATURES#NEGATIVE",
            "score": 0.9401068091392517,
            "clause": "nhưng loa ngoài hơi nhỏ nếu ngồi quán cà phê đông người."
          }
        ]
      },
      {
        "review_id": "r12",
        "bucket": "product",
        "label": "NO-SPAM",
        "decision_state": "NO_SPAM_TOP",
        "spam_probability": 0.03194952220508307,
        "match": {
          "status": "UNCERTAIN",
          "reason": "NO_SIGNAL",
          "evidence": null
        },
        "pairs": [
          {
            "pair": "GENERAL#NEUTRAL",
            "score": 0.9656813144683838,
            "clause": "Hàng dùng tạm ổn,"
          }
        ]
      }
    ],
    "errors": [],
    "warnings": [
      "CONTEXT_MODEL_NOT_DEPLOYED"
    ],
    "timing_ms": 2563,
    "trace": {
      "source": "RECORDED_EXECUTION",
      "endpoint": "/api/v1/product/analyze",
      "execution_model": "per_review_aggregated",
      "timing_note": "Pipeline chạy vòng lặp xử lý từng đánh giá một. Các mốc tiền xử lý kiểm tra độ dài, ReviewGuard, định tuyến, ReviewInsight và MatchGate hiển thị tổng thời gian cộng dồn theo loại công việc, không phải timeline chạy hàng loạt tuần tự từng tầng.",
      "total_ms": 2562.96,
      "stages": [
        {
          "id": "validation",
          "label": "Kiểm tra hợp lệ & giới hạn tải",
          "status": "completed",
          "duration_ms": 0.03,
          "timing_scope": "measured",
          "component": "reviewtrust.product.report.ProductReportService.build",
          "summary": "12 review gửi vào, 12 hợp lệ, 0 lỗi.",
          "details": {
            "submitted": 12,
            "valid": 12,
            "invalid": 0,
            "category": "Điện Thoai - Máy Tính"
          }
        },
        {
          "id": "target_detection",
          "label": "Nhận diện loại sản phẩm mục tiêu",
          "status": "completed",
          "duration_ms": 0.2,
          "timing_scope": "measured",
          "component": "reviewtrust.aggregation.relevance.target_type",
          "summary": "Chạy một lần trước vòng lặp review: loại sản phẩm mục tiêu = điện thoại.",
          "details": {
            "target_type": "điện thoại",
            "runs_once_before_review_loop": true
          }
        },
        {
          "id": "preprocessing",
          "label": "Kiểm tra độ dài sau chuẩn hóa (cộng dồn)",
          "status": "completed",
          "duration_ms": 0.28,
          "timing_scope": "aggregated_per_review",
          "component": "reviewtrust.text.normalize.project_light_v2",
          "summary": "Kiểm tra project_light_v2 trên 12 đánh giá dạng chuỗi (12 hợp lệ, 0 loại do rỗng/quá dài). Bước tách từ và mã hóa bên trong mô hình nằm trong tổng thời gian ReviewGuard.",
          "details": {
            "reviews_checked": 12,
            "valid_reviews": 12,
            "rejected_after_normalization": 0,
            "separate_from_guard_internal_preprocessing": true
          }
        },
        {
          "id": "guard_inference",
          "label": "Phân loại ReviewGuard (M4, cộng dồn)",
          "status": "completed",
          "duration_ms": 928.12,
          "timing_scope": "aggregated_per_review",
          "component": "ReviewGuard:M4",
          "summary": "Chấm xác suất 4 lớp (bao gồm tách từ, mã hóa và hiệu chỉnh nhiệt độ tích hợp) cho 12 review ở chế độ review_only; NO-SPAM=8, cắt độ dài=0.",
          "details": {
            "model_id": "M4",
            "inference_mode": "review_only",
            "reviews_scored": 12,
            "truncated_reviews": 0,
            "guard_classes": {
              "NO-SPAM": 8,
              "SPAM-1": 0,
              "SPAM-2": 2,
              "SPAM-3": 2
            },
            "includes_internal_preprocessing_and_calibration": true
          }
        },
        {
          "id": "routing",
          "label": "Định tuyến ban đầu routing_v1 (cộng dồn)",
          "status": "completed",
          "duration_ms": 0.38,
          "timing_scope": "aggregated_per_review",
          "component": "reviewtrust.aggregation.routing.route_v1",
          "summary": "Nhóm ban đầu (trước MatchGate): product=8, service=2, flagged=2, uncertain=0.",
          "details": {
            "initial_buckets": {
              "product": 8,
              "service": 2,
              "flagged": 2,
              "uncertain": 0,
              "context_mismatch": 0
            },
            "before_matchgate": true
          }
        },
        {
          "id": "insight",
          "label": "Trích xuất khía cạnh ReviewInsight (I2, cộng dồn)",
          "status": "completed",
          "duration_ms": 1614.58,
          "timing_scope": "aggregated_per_review",
          "component": "ReviewInsight:I2",
          "summary": "Chạy trên 10/12 review (nhánh product + service), bỏ qua 2 review flagged/uncertain; trích 18 cặp thô, giữ 18 cặp sau lọc SER&ACC nhánh dịch vụ.",
          "details": {
            "model_id": "I2",
            "reviews_executed": 10,
            "reviews_skipped": 2,
            "pairs_extracted_raw": 18,
            "pairs_retained": 18,
            "pairs_filtered_non_service": 0
          }
        },
        {
          "id": "matchgate",
          "label": "Kiểm tra khớp sản phẩm MatchGate (display_only, cộng dồn)",
          "status": "completed",
          "duration_ms": 16.95,
          "timing_scope": "aggregated_per_review",
          "component": "reviewtrust.aggregation.relevance.relevance_v1",
          "summary": "Kiểm tra 8 review nhánh product với loại SP mục tiêu 'điện thoại' (chế độ display_only, không đổi nhãn spam; chuyển sang context_mismatch: 0).",
          "details": {
            "mode": "display_only",
            "target_type": "điện thoại",
            "reviews_checked": 8,
            "reviews_skipped": 4,
            "status_counts": {
              "MATCH": 6,
              "MISMATCH": 1,
              "UNCERTAIN": 1
            },
            "reassigned_to_context_mismatch": 0,
            "final_buckets": {
              "product": 8,
              "service": 2,
              "flagged": 2,
              "uncertain": 0,
              "context_mismatch": 0
            }
          }
        },
        {
          "id": "aggregation",
          "label": "Tổng hợp bằng chứng aggregate_v1 (m_min=2)",
          "status": "completed",
          "duration_ms": 0.24,
          "timing_scope": "measured",
          "component": "reviewtrust.aggregation.aggregate.aggregate_v1",
          "summary": "Tổng hợp cuối cùng trên 8 review product và 2 review service: 2 điểm mạnh, 2 điểm yếu, 1 nhận định dịch vụ tách riêng.",
          "details": {
            "m_min": 2,
            "final_buckets": {
              "product": 8,
              "service": 2,
              "flagged": 2,
              "uncertain": 0,
              "context_mismatch": 0
            },
            "strengths": 2,
            "weaknesses": 2,
            "service_strengths": 1,
            "service_weaknesses": 0,
            "no_aspect_evidence": 0
          }
        }
      ]
    }
  },
  "recordedSingleReview": {
    "request_id": "3e124b72-d823-48b7-947b-2aa566bb9516",
    "bundle_id": "0063c4380092",
    "model_id": "M4",
    "inference_mode": "review_only",
    "calibration": {
      "applied": true,
      "temperature": 1.2120311692266492
    },
    "prediction": {
      "label": "SPAM-2",
      "label_vi": "Chỉ nói về thương hiệu, người bán hoặc giao hàng",
      "decision_state": "SPAM_TOP",
      "probabilities": {
        "NO-SPAM": 0.09065429696876191,
        "SPAM-1": 0.02042809764359815,
        "SPAM-2": 0.877476026288943,
        "SPAM-3": 0.011441579098697101
      },
      "spam_probability": 0.9093457030312381
    },
    "diagnostics": {
      "review_tokens": 20,
      "review_truncated": false,
      "description_windows_total": null,
      "description_windows_used": null,
      "description_token_coverage": null
    },
    "warnings": [
      "CONTEXT_MODEL_NOT_DEPLOYED"
    ],
    "timing_ms": 68,
    "trace": {
      "source": "RECORDED_EXECUTION",
      "endpoint": "/api/v1/analyze",
      "execution_model": "sequential_single_review",
      "timing_note": "Mỗi bước được đo đúng một lần trong cùng lượt xử lý yêu cầu. Bước hiệu chỉnh nhiệt độ được tích hợp ngay trong phép tính đầu ra ReviewGuard nên không đo riêng.",
      "total_ms": 71.17,
      "stages": [
        {
          "id": "validation",
          "label": "Kiểm tra hợp lệ & giới hạn độ dài",
          "status": "completed",
          "duration_ms": 0.39,
          "timing_scope": "measured",
          "component": "reviewtrust.serving.app.analyze",
          "summary": "Review 98 ký tự; ngữ cảnh SP kèm theo: có.",
          "details": {
            "review_codepoints": 98,
            "context_supplied": true
          }
        },
        {
          "id": "preprocessing",
          "label": "Tiền xử lý & mã hóa đầu vào",
          "status": "completed",
          "duration_ms": 2.59,
          "timing_scope": "measured",
          "component": "reviewtrust.serving.neural.NeuralInference.prepare_review",
          "summary": "Chạy một lần project_light_v2, chuẩn hóa dấu, tách từ và mã hóa 20 token (cắt độ dài: không).",
          "details": {
            "input_codepoints": 98,
            "scope": "project_light_v2 + tone_v1 + RDRSegmenter + PhoBERT BPE",
            "review_tokens": 20,
            "review_truncated": false,
            "single_pass_shared_with_inference": true
          }
        },
        {
          "id": "guard_inference",
          "label": "Suy luận ReviewGuard (M4)",
          "status": "completed",
          "duration_ms": 65.82,
          "timing_scope": "measured",
          "component": "ReviewGuard:M4",
          "summary": "Chấm xác suất 4 lớp ở chế độ review_only (bao gồm hiệu chỉnh nhiệt độ tích hợp); tokens=20, cắt độ dài=không.",
          "details": {
            "model_id": "M4",
            "inference_mode": "review_only",
            "review_tokens": 20,
            "review_truncated": false,
            "includes_fused_calibration": true
          }
        },
        {
          "id": "calibration",
          "label": "Hiệu chỉnh nhiệt độ (Temperature Scaling)",
          "status": "completed",
          "duration_ms": null,
          "timing_scope": "fused_unmeasured",
          "component": "temperature_scaling_v1",
          "summary": "Áp dụng T = 1.212031 (tích hợp trong bước suy luận ReviewGuard, không đo riêng; giữ nguyên argmax).",
          "details": {
            "applied": true,
            "temperature": 1.2120311692266492,
            "fused_in_guard_pass": true,
            "measured_separately": false
          }
        },
        {
          "id": "routing",
          "label": "Quyết định trạng thái & định tuyến routing_v1",
          "status": "completed",
          "duration_ms": 0.07,
          "timing_scope": "measured",
          "component": "reviewtrust.aggregation.routing.route_v1",
          "summary": "Nhãn SPAM-2, trạng thái SPAM_TOP, bucket service.",
          "details": {
            "label": "SPAM-2",
            "decision_state": "SPAM_TOP",
            "spam_probability": 0.909346,
            "bucket": "service"
          }
        },
        {
          "id": "insight",
          "label": "Trích xuất khía cạnh ReviewInsight",
          "status": "skipped",
          "duration_ms": 0.0,
          "timing_scope": "skipped",
          "component": "ReviewInsight",
          "summary": "Bỏ qua: endpoint /api/v1/analyze chỉ chạy ReviewGuard cho 1 review.",
          "details": {
            "reason": "single_review_endpoint_guard_only"
          }
        },
        {
          "id": "matchgate",
          "label": "Kiểm tra đúng sản phẩm MatchGate",
          "status": "skipped",
          "duration_ms": 0.0,
          "timing_scope": "skipped",
          "component": "MatchGate:relevance_v1",
          "summary": "Bỏ qua: MatchGate chỉ chạy trong pipeline báo cáo sản phẩm /api/v1/product/analyze.",
          "details": {
            "reason": "single_review_endpoint_guard_only"
          }
        }
      ]
    }
  }
});
