/* Keep the deadline active until the last byte, including on older WebViews. */
function deckRequest(path,options,ms){
 var limit=ms||(path==='/api/library'?27000:path==='/api/action'?30000:path==='/api/editor'?32000:path==='/api/gps'?4800:12000);
 var controller=typeof AbortController==='function'?new AbortController():null;
 var timer,init=options||{};
 if(controller)init.signal=controller.signal;
 var deadline=new Promise(function(_,reject){
  timer=setTimeout(function(){
   reject(new Error('The PC did not respond in time.'));
   if(controller)controller.abort();
  },limit);
 });
 var work=fetch(path,init).then(function(response){
  return response.blob().then(function(blob){
   return {ok:response.ok,status:response.status,headers:response.headers,
    blob:function(){return Promise.resolve(blob);},
    json:function(){
     return new Promise(function(resolve,reject){
      var reader=new FileReader();
      function invalid(){reject(new Error('Unexpected response from the PC. Try again.'));}
      reader.onerror=invalid;
      reader.onload=function(){try{resolve(JSON.parse(reader.result));}catch(e){invalid();}};
      reader.readAsText(blob);
     });
    }
   };
  });
 });
 return Promise.race([work,deadline]).then(function(r){clearTimeout(timer);return r;},function(e){clearTimeout(timer);throw e;});
}
