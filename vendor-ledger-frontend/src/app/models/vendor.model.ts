
export interface Vendor {
  vendorId: number;
  vendorName: string;
  gstNumber: string | null;
  phone: string | null;
  address: string | null;
  place: string | null;
  createdAt: string;
  updatedAt: string;
  active: boolean;
}
