export interface BillItem {
  itemId: number;
  itemName: string;
  quantity: number;
  unitPrice: number;
  amount: number;
}

export interface Bill {
  billId: number;
  vendorId: number;
  vendorName: string;
  invoiceNumber: string | null;
  billDate: string | null;
  gstNumber: string | null;
  place: string | null;
  subtotal: number | null;
  taxAmount: number | null;
  totalAmount: number | null;
  status: string;
  uploadedAt: string;
  items: BillItem[];
  originalFilename: string;
}