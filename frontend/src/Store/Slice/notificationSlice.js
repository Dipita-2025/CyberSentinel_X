
import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  message: "",
  type: "error",
  category: "essential",
};

const notificationSlice = createSlice({
  name: "notification",
  initialState,

  reducers: {
    showNotification: (state, action) => {
      state.message = action.payload.message;
      state.type = action.payload.type || "error";
      state.category = action.payload.category || "essential";
    },

    clearNotification: (state) => {
      state.message = "";
      state.type = "error";
      state.category = "essential";
    },
  },
});

export const { showNotification, clearNotification } =
  notificationSlice.actions;

export default notificationSlice.reducer;
