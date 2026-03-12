<script setup lang="ts">
    import { onMounted } from 'vue';
    const status = reactive({status: "Connecting"});
    onMounted(()=>{
        fetch("/api/health").then((data)=> {
            return data.json();
        }).then((data)=>{
            if (data?.status == "ok")
                status.status = "Backend is up"
            else
                status.status = "Backend is down"
        }).catch(err=>{
            status.status = "Backend is down"
        });
    });
</script>
<template>
     <UCard variant="subtle">
    <template #header>
      Backend health status
    </template>
    <template #default>
        {{status.status}}
    </template>
    <!--<Placeholder class="h-32" />-->
  </UCard>
</template>