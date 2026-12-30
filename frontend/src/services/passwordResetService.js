
import api from "../config/api";

const passwordResetService = {
  // Get pending password reset requests
  getPendingRequests: async () => {
    const response = await api.get("/admin/password-reset-requests");
    return response.data;
  },

  // Get approved password reset requests
  getApprovedRequests: async () => {
    const response = await api.get(
      "/admin/password-reset-requests/approved"
    );
    return response.data;
  },


  // Approve a password reset request
  approveRequest: async (requestId, adminNote = "") => {
    const response = await api.post(
      `/admin/password-reset-requests/${requestId}/approve`,
      null,
      {
        params: { admin_note: adminNote },
      }
    );

    return response.data;
  },

  // Resend password reset email
  resendRequest: async (requestId) => {
    const response = await api.post(
      `/admin/password-reset-requests/${requestId}/resend`
    );

    return response.data;
  },

  // Reject a password reset request
  rejectRequest: async (requestId, adminNote = "") => {
    const response = await api.post(
      `/admin/password-reset-requests/${requestId}/reject`,
      null,
      {
        params: { admin_note: adminNote },
      }
    );

    return response.data;
  },
};

export default passwordResetService;
