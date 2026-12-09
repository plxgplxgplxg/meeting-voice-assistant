"use client";

import React, { type ReactNode } from "react";
import { Button } from "./Button";
import { Modal, ModalActions } from "./Modal";

interface ConfirmDialogProps {
  title: string;
  /** What is about to be deleted and what follows from it. */
  description: ReactNode;
  confirmLabel: string;
  isBusy?: boolean;
  /** Keeps the confirm button inactive until the dialog has what it needs, e.g. a typed code. */
  confirmDisabled?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * Confirmation for destructive actions; the safe choice (cancel) holds the initial focus.
 *
 * @param props - Heading, a description naming the target and the consequence, the confirm
 *   button label, a busy flag and the two handlers.
 * @returns The dialog.
 */
export function ConfirmDialog({
  title,
  description,
  confirmLabel,
  isBusy = false,
  confirmDisabled = false,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  return (
    <Modal title={title} size="sm" showCloseButton={false} onClose={onCancel}>
      <div className="space-y-4 pt-1">
        <div className="text-sm text-ink-soft">{description}</div>
        <ModalActions>
          <Button variant="ghost" data-autofocus onClick={onCancel}>
            Hủy
          </Button>
          <Button variant="danger" loading={isBusy} disabled={confirmDisabled} onClick={onConfirm}>
            {confirmLabel}
          </Button>
        </ModalActions>
      </div>
    </Modal>
  );
}
