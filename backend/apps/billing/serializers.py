from rest_framework import serializers

from .models import Invoice, InvoiceLine, Payment
from .services import invoice_paid_paise


class InvoiceLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoiceLine
        fields = [
            "id",
            "description",
            "kind",
            "quantity",
            "unit_price_paise",
            "gst_rate_bp",
        ]
        read_only_fields = fields


class PaymentSerializer(serializers.ModelSerializer):
    received_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "invoice",
            "amount_paise",
            "method",
            "reference",
            "gateway_payment_id",
            "reversal_of",
            "received_by",
            "received_by_name",
            "received_at",
        ]
        read_only_fields = fields

    def get_received_by_name(self, obj):
        if obj.received_by is None:
            return None
        return obj.received_by.get_full_name() or obj.received_by.username


class InvoiceSerializer(serializers.ModelSerializer):
    learner_name = serializers.SerializerMethodField()
    paid_paise = serializers.SerializerMethodField()
    balance_paise = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = [
            "id",
            "number",
            "learner",
            "learner_name",
            "enrollment",
            "status",
            "issued_at",
            "subtotal_paise",
            "gst_paise",
            "govt_fee_paise",
            "total_paise",
            "paid_paise",
            "balance_paise",
            "razorpay_link_id",
            "razorpay_link_url",
            "created_at",
        ]
        read_only_fields = fields

    def get_learner_name(self, obj):
        return obj.learner.user.get_full_name() or obj.learner.user.username

    def get_paid_paise(self, obj):
        return invoice_paid_paise(obj)

    def get_balance_paise(self, obj):
        return max(0, obj.total_paise - invoice_paid_paise(obj))


class InvoiceDetailSerializer(InvoiceSerializer):
    lines = InvoiceLineSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta(InvoiceSerializer.Meta):
        fields = InvoiceSerializer.Meta.fields + ["lines", "payments"]
        read_only_fields = fields


class RecordPaymentSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1)
    method = serializers.ChoiceField(choices=Payment.Method.choices)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    gateway_payment_id = serializers.CharField(
        max_length=100,
        required=False,
        allow_null=True,
        allow_blank=True,
        default=None,
    )


class CreateInvoiceSerializer(serializers.Serializer):
    enrollment_id = serializers.UUIDField()
    rto_fee_paise = serializers.IntegerField(min_value=0, required=False, default=0)
    split_instalments = serializers.BooleanField(required=False, default=False)
