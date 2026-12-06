// React
import { useMemo, useState } from "react";

// Third Party
import { useQueryClient } from "@tanstack/react-query";
import { BaseModal, BaseTable, ModalSize } from "aa-geuthur-react";
import { Image, Nav } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA TaxSystem
import { accountHistoryQueryKeys } from "@/Api/calls/accountHistory";
import { dashboardQueryKeys } from "@/Api/calls/dashboard";
import { membersQueryKeys } from "@/Api/calls/members";
import { paymentsQueryKeys } from "@/Api/calls/payments";
import { taxAccountsQueryKeys } from "@/Api/calls/taxAccounts";
import type { components } from "@/Api/OpenApi";
import { useMemberPayments } from "@/Components/OwnerManage/Hooks";
import {
  AccountHistoryTable,
  PaymentActionButtons,
  PaymentActionModals,
} from "@/Components/Payments";
import { usePaymentActions } from "@/Components/Payments/Hooks";
import { getPaymentColumns } from "@/Components/Tables";

type PaymentRow = components["schemas"]["PaymentSchema"];

interface MemberPaymentsModalProps {
  ownerId: number;
  characterId: number | null;
  characterName: string;
  characterPortrait?: string;
  show: boolean;
  onClose: () => void;
}

export function MemberPaymentsModal({
  ownerId,
  characterId,
  characterName,
  characterPortrait,
  show,
  onClose,
}: MemberPaymentsModalProps) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<"payments" | "history">("payments");

  const { data: payments, isLoading, isError } = useMemberPayments(ownerId, characterId, show);

  const invalidateAll = () => {
    if (characterId) {
      queryClient.invalidateQueries({
        queryKey: membersQueryKeys.payments(ownerId, characterId),
      });
      queryClient.invalidateQueries({
        queryKey: accountHistoryQueryKeys.history(ownerId, characterId),
      });
    }
    queryClient.invalidateQueries({ queryKey: taxAccountsQueryKeys.accounts(ownerId) });
    queryClient.invalidateQueries({ queryKey: paymentsQueryKeys.payments(ownerId) });
    queryClient.invalidateQueries({ queryKey: dashboardQueryKeys.dashboard(ownerId) });
  };

  const {
    approve,
    undo,
    rejectingPayment,
    setRejectingPayment,
    rejectComment,
    setRejectComment,
    confirmReject,
    deletingPayment,
    setDeletingPayment,
    deleteComment,
    setDeleteComment,
    confirmDelete,
    isPending,
  } = usePaymentActions({
    ownerId,
    onSuccess: invalidateAll,
  });

  const columns = useMemo(
    () =>
      getPaymentColumns<PaymentRow>({
        t,
        showCharacter: false,
        showReviser: true,
        renderActions: (p) => (
          <PaymentActionButtons
            payment={p}
            onApprove={approve}
            onReject={setRejectingPayment}
            onUndo={undo}
            onDelete={setDeletingPayment}
            isPending={isPending}
          />
        ),
      }),
    [t, approve, setRejectingPayment, undo, setDeletingPayment, isPending],
  );

  return (
    <>
      <BaseModal
        show={show}
        onHide={onClose}
        size={ModalSize.extraLarge}
        title={
          <div className="d-flex align-items-center gap-3">
            {characterPortrait && (
              <Image
                src={characterPortrait}
                roundedCircle
                width={40}
                height={40}
                alt={characterName}
              />
            )}
            <div>
              <div className="h5 mb-0">{characterName}</div>
              <small className="fs-6">
                {t("Payment History & Activities")}
              </small>
            </div>
          </div>
        }
        bodyClassName="aa-panel"
      >
        <Nav variant="tabs" className="mb-3">
          <Nav.Item>
            <Nav.Link active={activeTab === "payments"} onClick={() => setActiveTab("payments")}>
              {t("Payments")}
            </Nav.Link>
          </Nav.Item>
          <Nav.Item>
            <Nav.Link active={activeTab === "history"} onClick={() => setActiveTab("history")}>
              {t("Account History")}
            </Nav.Link>
          </Nav.Item>
        </Nav>
        {activeTab === "history" ? (
          <AccountHistoryTable ownerId={ownerId} characterId={characterId} enabled={show} />
        ) : isError ? (
          <div className="p-4 text-center text-danger">
            {t("Failed to load member payments.")}
          </div>
        ) : (
          <BaseTable
            variant="light"
            data={payments || []}
            columns={columns}
            isFetching={isLoading}
            emptyText={t("No payments found for this member.")}
          />
        )}
      </BaseModal>

      <PaymentActionModals
        rejectingPayment={rejectingPayment}
        rejectComment={rejectComment}
        onRejectCommentChange={setRejectComment}
        onCancelReject={() => setRejectingPayment(null)}
        onConfirmReject={confirmReject}
        deletingPayment={deletingPayment}
        deleteComment={deleteComment}
        onDeleteCommentChange={setDeleteComment}
        onCancelDelete={() => setDeletingPayment(null)}
        onConfirmDelete={confirmDelete}
        isPending={isPending}
      />
    </>
  );
}

export default MemberPaymentsModal;
