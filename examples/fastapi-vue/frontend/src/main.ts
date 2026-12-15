import { createApp } from 'vue'
import { createIAM } from '@iam-platform/vue'
import App from './App.vue'
const iam = createIAM()
createApp(App).use(iam).mount('#app')
void iam.load()
