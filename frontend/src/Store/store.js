import { configureStore } from "@reduxjs/toolkit";

import authReducer from "./Slice/authSlice";
import notificationReducer from "./Slice/notificationSlice";
import analyticsReducer from "./Slice/analyticsSlice";

const store = configureStore({
  reducer: {
    auth: authReducer,
    notification: notificationReducer,
    analytics: analyticsReducer,
  },
});

export default store;
