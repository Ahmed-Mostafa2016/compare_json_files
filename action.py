# -*- mode: python; python-indent: 4 -*-
import ncs
from ncs.application import Service
from ncs.dp import Action
import _ncs
from .main_run import main
from .modeling import modeling
from .reader import reader
from datetime import datetime
from multiprocessing import Pool
import json
import os



# ---------------
# ACTIONS EXAMPLE
# ---------------
class comparison(Action):
    @Action.action
    def cb_action(self, uinfo, name, kp, input, output, trans):
        _ncs.dp.action_set_timeout(uinfo, 1800)
        self.log.info("the comparison started")
        modobj = modeling()
        robj = reader('')
        data = ''
        if input.device_name is not None:
            robj.set_filepath(input.template_file)
            data = robj.read_json()
            robj.set_filepath(f"{data['CheckQueue']['TemplateFolderPath']}bulk_{input.device_name}.json")
            data = robj.read_json()
        elif input.template_file is not None and input.template_json is None:
            robj.set_filepath(input.template_file)
            data = robj.read_json()
        elif (input.template_file is None and input.template_json is not None) or \
                (input.template_file is not None and input.template_json is not None):
            data = json.loads(input.template_json)
        else:
            raise Exception("Bulk file and Bulk JSON are empty")
        # robj = reader(input.BulkFile)
        # data = robj.read_json()
        li = modobj.get_template_qeueu(data)
        bulk_logic = ''
        res = '\n\n#####################################################################\n'
        log_res = '\n\n#####################################################################\n'
        json_res = {}
        c = len(li)
        dt_started = datetime.now()
        mobj = main('', [], '', {})
        self.log.info(f"wrokers number: 5")
        self.log.info(f"templates pathes {li[1]}")
        self.log.info("create multiprocessing pool")
        p = Pool(5)
        results = p.map(mobj.run, li[1])
        p.close()
        self.log.info("the multiprocessing pool closed")
        count_empty_files = 0
        self.log.info("run the result reformating loop")
        for index, res_item in enumerate(results):
            self.log.info(f"template process time: {index} {res_item[-3]}")
            self.log.info(f"all time: {index} {res_item[-2]}")
            self.log.info(f"eval time: {index} {res_item[-1]}")
            Template_info = ('Template file:' + res_item[2] + ' ,Printout1:' + res_item[3] +
                         ' ,Printout2:' + res_item[4] + ' ,OutputPath:' + li[0] + '\n\n')
            res = res + Template_info +\
                  str(res_item[0]) +\
                  '\n###############################################################################################\n'
            if res_item[1] is False and "file is empty" in res_item[0]:
                count_empty_files += 1
                bulk_logic = bulk_logic + ' True and '
            else:
                bulk_logic = bulk_logic + str(res_item[1]) + ' and '
            if res_item[5] != '':
                log_res += Template_info
                log_res += res_item[5] +'\n###############################################################\n'
            key = list(res_item[6].keys())
            try:
                if key[0] not in json_res:
                    json_res[key[0]] = [res_item[6][key[0]]]
                else:
                    tli = json_res[key[0]]
                    tli.append(res_item[6][key[0]])
                    json_res[key[0]] = tli
            except:
                pass
        if count_empty_files == len(results):
            logic = False
        else:
            logic = eval(bulk_logic[:-5])
        res = "Bulk Output = " + str(logic) + res
        log_res = "Bulk Output = " + str(logic) + log_res
        json_res["Bulk Output"] = logic
        mobj.export_data(res, (li[0] + "Full_log.txt"))
        mobj.export_data(log_res, (li[0] + "problems.txt"))
        mobj.export_data(json.dumps(json_res), (li[0] + "Full_log.json"))
        if input.problem == "yes":
            output.message = log_res
        else:
            output.message = res
        if os.path.exists(f"{data['CheckQueue']['TemplateFolderPath']}bulk_{input.device_name}.json"):
            os.remove(f"{data['CheckQueue']['TemplateFolderPath']}bulk_{input.device_name}.json")
        dt_ended = datetime.now()
        print((dt_ended - dt_started).total_seconds())
        self.log.info((dt_ended - dt_started).total_seconds())



# ------------------------
# SERVICE CALLBACK EXAMPLE
# ------------------------
class ServiceCallbacks(Service):

    # The create() callback is invoked inside NCS FASTMAP and
    # must always exist.
    @Service.create
    def cb_create(self, tctx, root, service, proplist):
        self.log.info('Service create(service=', service._path, ')')


    # The pre_modification() and post_modification() callbacks are optional,
    # and are invoked outside FASTMAP. pre_modification() is invoked before
    # create, update, or delete of the service, as indicated by the enum
    # ncs_service_operation op parameter. Conversely
    # post_modification() is invoked after create, update, or delete
    # of the service. These functions can be useful e.g. for
    # allocations that should be stored and existing also when the
    # service instance is removed.

    # @Service.pre_lock_create
    # def cb_pre_lock_create(self, tctx, root, service, proplist):
    #     self.log.info('Service plcreate(service=', service._path, ')')

    # @Service.pre_modification
    # def cb_pre_modification(self, tctx, op, kp, root, proplist):
    #     self.log.info('Service premod(service=', kp, ')')

    # @Service.post_modification
    # def cb_post_modification(self, tctx, op, kp, root, proplist):
    #     self.log.info('Service postmod(service=', kp, ')')


# ---------------------------------------------
# COMPONENT THREAD THAT WILL BE STARTED BY NCS.
# ---------------------------------------------
class Action(ncs.application.Application):
    def setup(self):
        # The application class sets up logging for us. It is accessible
        # through 'self.log' and is a ncs.log.Log instance.
        self.log.info('Action RUNNING')

        # Service callbacks require a registration for a 'service point',
        # as specified in the corresponding data model.
        #
        #self.register_service('tb-comparator_v2-servicepoint', ServiceCallbacks)

        # When using actions, this is how we register them:
        #
        self.register_action('tb-comparator-action', comparison)

        # If we registered any callback(s) above, the Application class
        # took care of creating a daemon (related to the service/action point).

        # When this setup method is finished, all registrations are
        # considered done and the application is 'started'.

    def teardown(self):
        # When the application is finished (which would happen if NCS went
        # down, packages were reloaded or some error occurred) this teardown
        # method will be called.

        self.log.info('Action FINISHED')
