import { contextBridge, ipcRenderer } from 'electron'
import { KANAELE } from '../shared/api'

contextBridge.exposeInMainWorld('api', Object.fromEntries(
  KANAELE.map((k) => [k, (...args: unknown[]) => ipcRenderer.invoke(k, ...args)])
))
