import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  lastUpdated: null,
};

const analyticsSlice = createSlice({
  name: "analytics",
  initialState,
  reducers: {
    setLastUpdated: (state, action) => {
      state.lastUpdated = action.payload;
    },
  },
});

export const { setLastUpdated } = analyticsSlice.actions;

export default analyticsSlice.reducer;
