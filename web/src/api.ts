import * as live from "./apiLive";
import * as demo from "./apiDemo";

export type {
  DatasetMeta, Row, DatasetResponse, PaperTrade, PaperState, OrderInput,
} from "./apiLive";

export const isDemo = import.meta.env.MODE === "demo";
const impl = isDemo ? demo : live;

export const getHealth = impl.getHealth;
export const getDatasets = impl.getDatasets;
export const getDataset = impl.getDataset;
export const getPaperState = impl.getPaperState;
export const placeOrder = impl.placeOrder;
export const resetPaper = impl.resetPaper;
