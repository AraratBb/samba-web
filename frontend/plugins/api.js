// API plugin for Nuxt

import api from '~/services/api';

export default defineNuxtPlugin((nuxtApp) => {
  return {
    provide: {
      api
    }
  };
});